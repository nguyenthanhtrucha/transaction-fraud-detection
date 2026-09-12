"""Create a separate test database, migrate it, run real PostgreSQL/API checks.

    python tests/run_integration.py
"""
import os
import subprocess
import sys
from pathlib import Path

import psycopg2

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / 'apps' / 'api'))
from app.db.session import engine  # noqa: E402

ALEMBIC = [sys.executable, '-m', 'alembic', '-c', str(REPO_ROOT / 'database' / 'alembic.ini')]

url = engine.url.set(database='tmfd_rule_str_test')
admin_url = engine.url.set(drivername='postgresql', database='postgres').render_as_string(hide_password=False)
conn = psycopg2.connect(admin_url)
conn.autocommit = True
with conn.cursor() as cur:
    # Database kiểm thử dùng một lần: tạo lại mỗi lần chạy để luôn khớp chuỗi migration hiện hành.
    cur.execute('DROP DATABASE IF EXISTS tmfd_rule_str_test WITH (FORCE)')
    cur.execute("CREATE DATABASE tmfd_rule_str_test ENCODING 'UTF8' TEMPLATE template0")
conn.close()
env = dict(os.environ, DATABASE_URL=url.render_as_string(hide_password=False), TMFD_INTEGRATION='1',
           EVIDENCE_STORAGE_DIR=str(REPO_ROOT / '.local' / 'test-evidence'), PYTHONUTF8='1')
subprocess.run(ALEMBIC + ['upgrade', 'head'], cwd=REPO_ROOT, env=env, check=True)
subprocess.run(ALEMBIC + ['check'], cwd=REPO_ROOT, env=env, check=True)
subprocess.run([sys.executable, '-m', 'pytest', 'tests/integration', 'tests/api', '-q', '--tb=short'],
               cwd=REPO_ROOT, env=env, check=True)
