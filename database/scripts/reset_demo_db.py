"""Build (or rebuild) the local DEMO database: schema, seeds, generated history, demo workflow.

    python -m database.scripts.reset_demo_db --yes          # backup, DROP + CREATE, migrate, seed, generate
    python -m database.scripts.reset_demo_db --if-empty     # migrate + seed + generate only when no customers exist

Only the dedicated demo databases (tmfd, tmfd_feedback) can be dropped. The
previous database is dumped to .local/backups/ first (pg_dump -Fc) unless
--no-backup is given; evidence files of the old database are moved there too.
Run from the repository root.
"""
import argparse
import os
import random
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import psycopg2
from psycopg2 import sql

from app.core.config import settings
from database import REPO_ROOT

BACKUP_DIR = REPO_ROOT / '.local' / 'backups'
ALLOWED_DATABASES = {'tmfd', 'tmfd_feedback'}


def _url():
    return urlparse(settings.database_url.replace('postgresql+psycopg2://', 'postgresql://'))


def _admin_connection():
    url = _url()
    conn = psycopg2.connect(host=url.hostname, port=url.port or 5432, user=url.username,
                            password=url.password, dbname='postgres')
    conn.autocommit = True
    return conn


def _pg_tool(name: str) -> str:
    for base in (os.environ.get('PG_BIN'), r'C:\Program Files\PostgreSQL\18\bin', r'C:\Program Files\PostgreSQL\16\bin'):
        if base and (Path(base) / f'{name}.exe').exists():
            return str(Path(base) / f'{name}.exe')
    return name


def backup(database: str) -> Path | None:
    url = _url()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    target = BACKUP_DIR / f'{database}-{stamp}.dump'
    env = dict(os.environ, PGPASSWORD=url.password or '')
    result = subprocess.run([_pg_tool('pg_dump'), '-h', url.hostname, '-p', str(url.port or 5432), '-U', url.username,
                             '-Fc', '-f', str(target), database], env=env, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f'pg_dump thất bại: {result.stderr.strip()[:400]}')
    evidence = Path(settings.evidence_storage_dir)
    if evidence.is_dir() and any(evidence.iterdir()):
        shutil.move(str(evidence), BACKUP_DIR / f'evidence-{stamp}')
    return target


def _create(cur, database: str):
    cur.execute(sql.SQL('CREATE DATABASE {} ENCODING {} TEMPLATE template0').format(
        sql.Identifier(database), sql.Literal('UTF8')))


def recreate(database: str):
    # Không dùng `with conn:` — psycopg2 mở transaction block, DROP/CREATE DATABASE sẽ bị từ chối.
    conn = _admin_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(database)))
            _create(cur, database)
    finally:
        conn.close()


def ensure_exists(database: str):
    conn = _admin_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT 1 FROM pg_database WHERE datname=%s', (database,))
            if cur.fetchone() is None:
                _create(cur, database)
    finally:
        conn.close()


def migrate():
    subprocess.run([sys.executable, '-m', 'alembic', '-c', str(REPO_ROOT / 'database' / 'alembic.ini'),
                    'upgrade', 'head'], cwd=REPO_ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description='Dựng lại database demo hệ thống giám sát giao dịch và phát hiện gian lận')
    parser.add_argument('--yes', action='store_true', help='Xác nhận DROP database demo hiện tại')
    parser.add_argument('--if-empty', action='store_true', help='Không xoá gì; chỉ nạp khi chưa có khách hàng')
    parser.add_argument('--no-backup', action='store_true')
    parser.add_argument('--customers', type=int, default=1000)
    parser.add_argument('--days', type=int, default=30)
    parser.add_argument('--seed', type=int, default=20260911)
    parser.add_argument('--workers', type=int, default=max(1, min(6, (os.cpu_count() or 2) - 2)))
    args = parser.parse_args()

    database = _url().path.lstrip('/')
    if database not in ALLOWED_DATABASES:
        parser.error(f'Chỉ dựng lại database demo {sorted(ALLOWED_DATABASES)}; DATABASE_URL đang trỏ tới {database!r}')
    if args.if_empty:
        ensure_exists(database)
    else:
        if not args.yes:
            parser.error('Thao tác sẽ xoá database demo; thêm --yes để xác nhận')
        if not args.no_backup:
            try:
                print(f'Sao lưu database cũ: {backup(database)}')
            except psycopg2.OperationalError:
                pass
        recreate(database)
    migrate()

    # Import sau khi migrate: engine của app trỏ đúng database vừa tạo.
    from sqlalchemy import func, select
    from app.db.session import SessionLocal
    from app.db.models import Alert, Customer, Transaction
    from database.generators import history
    from database.seeds import demo_workflow
    from database.seeds.staff import seed_staff
    from database.seeds.watchlist import seed_reference_watchlist

    with SessionLocal() as db:
        seed_staff(db)
        seed_reference_watchlist(db)
        db.commit()
        if db.scalar(select(func.count()).select_from(Customer)):
            print('Database đã có dữ liệu khách hàng — bỏ qua bước sinh dữ liệu.')
            return

    now = datetime.now(timezone.utc)
    ds = history.build_dataset(args.seed, args.customers, args.days, now)
    print(f'Sinh {len(ds.parties)} khách hàng, {len(ds.transactions)} giao dịch, {len(ds.scenarios)} kịch bản')
    tx_ids = history.load_dataset(ds)
    print(history.evaluate(ds, tx_ids, args.workers))
    rows = history.verify(ds, tx_ids)
    all_ok = history.print_report(rows)

    with SessionLocal() as db:
        stats = demo_workflow.run(db, ds, tx_ids, now, args.seed)
        db.commit()
        summary = {
            'customers': db.scalar(select(func.count()).select_from(Customer)),
            'transactions': db.scalar(select(func.count()).select_from(Transaction)),
            'alerts': db.scalar(select(func.count()).select_from(Alert)),
            'open_alerts': db.scalar(select(func.count()).select_from(Alert).where(Alert.status == 'OPEN')),
            **stats,
        }
    print(summary)
    print('Đăng nhập demo: mainth (Analyst) · khoavm (Compliance Officer) · longhd (Admin); '
          'tài khoản mới dùng mật khẩu trong DEMO_USER_PASSWORD (start-local.ps1: .local/demo-password.txt)')
    if not all_ok:
        sys.exit('Có kịch bản không cho ra kết quả kỳ vọng — xem .local/demo-scenarios.json')


if __name__ == '__main__':
    main()
