"""Generate N days of synthetic banking history for the demo DB and score it with the real engine.

    python -m database.generators.history --customers 1000 --days 30 --seed 20260911

The loader writes SOURCE data only (customers, accounts, devices, transactions,
authentication events, scenario watchlist entries). Every risk score, rule match,
regulatory flag and alert is then produced by app.monitoring.pipeline —
exactly what the queue worker would do — never inserted by hand. Scenario labels
(ground truth) go to .local/demo-scenarios.json, not into the database.
"""
import argparse
import csv
import io
import json
import random
import time
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from multiprocessing import get_context
from uuid import UUID

import psycopg2
from sqlalchemy import select, text

from app.core.config import settings
from database import REPO_ROOT
from database.generators.behavior import NormalBehavior
from database.generators.model import AuthSpec, Party, ScenarioResult, TxSpec, WatchlistSpec, seeded_uuid7
from database.generators.population import Population
from database.generators.scenarios import BACKGROUND_FALSE_POSITIVES, SCENARIOS, ScenarioContext, history_anchor

LABELS_FILE = REPO_ROOT / '.local' / 'demo-scenarios.json'
MULE_PERSONAS = ['student', 'factory', 'freelance', 'driver']


class HistoryContext(ScenarioContext):
    def __init__(self, rng: random.Random, population: Population, normal: list[TxSpec] = ()):
        super().__init__(rng)
        self.pop = population
        # Số tài khoản -> thời điểm các giao dịch nền (đã sắp xếp), để kịch bản cần cửa sổ
        # "sạch" không bị giao dịch thường chen ngang.
        self.activity: dict[str, list[datetime]] = defaultdict(list)
        for t in normal:
            for number in (t.source, t.destination):
                if number:
                    self.activity[number].append(t.occurred_at)
        for moments in self.activity.values():
            moments.sort()

    def is_quiet(self, party: Party, start: datetime, end: datetime) -> bool:
        moments = self.activity.get(party.bank.account_number, [])
        i = bisect_left(moments, start)
        return i == len(moments) or moments[i] > end

    def pick(self, personas=None, *, predicate=None) -> Party:
        pool = [p for p in self.pop.individuals
                if p.key not in self.used and (personas is None or p.persona in personas)
                and p.bank.opened_at < self.anchor_at - timedelta(days=60)
                and (predicate is None or predicate(p))]
        if not pool:
            raise RuntimeError(f'Không đủ khách hàng phù hợp cho kịch bản ({personas})')
        party = self.rng.choice(pool)
        self.used.add(party.key)
        return party

    def pick_business(self, persona: str) -> Party:
        pool = {'employer': self.pop.employers, 'merchant': self.pop.merchants, 'biller': self.pop.billers}[persona]
        free = [p for p in pool if p.key not in self.used] or pool
        party = self.rng.choice(free)
        if persona != 'biller':
            self.used.add(party.key)
        return party

    def new_party(self, persona: str, *, days_old: float, reason: str, watchlisted: bool = False) -> Party:
        opened = self.anchor_at - timedelta(days=days_old)
        party = self.pop.individual(persona=self.rng.choice(MULE_PERSONAS), onboarded_at=opened - timedelta(hours=2),
                                    key_prefix='M', wallet=False)
        party.persona = 'mule_new' if persona == 'mule_new' else 'mule'
        party.onboarded_at = opened - timedelta(hours=2)
        party.bank.opened_at = opened
        party.card = None
        party.devices = party.devices[:1]
        for device in party.devices:
            device.registered_at = opened + timedelta(hours=1)
        self.used.add(party.key)
        return party


@dataclass
class Dataset:
    seed: int
    now: datetime
    population: Population
    transactions: list[TxSpec]
    scenarios: list[ScenarioResult]
    auth_events: list[AuthSpec] = field(default_factory=list)
    watchlist: list[WatchlistSpec] = field(default_factory=list)

    @property
    def parties(self) -> list[Party]:
        return self.population.parties

    def owner_of(self) -> dict[str, Party]:
        return {a.account_number: p for p in self.parties for a in p.accounts()}


def build_dataset(seed: int, customers: int, days: int, now: datetime | None = None) -> Dataset:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    pop = Population(seed, customers, now, days)
    behavior = NormalBehavior(pop, random.Random(seed * 7919 + 17))
    normal = behavior.generate(now - timedelta(days=days), now - timedelta(minutes=15))
    outbound = Counter(t.source for t in normal if t.source)
    for person in pop.individuals:
        person.outbound_count = outbound[person.bank.account_number]

    ctx = HistoryContext(random.Random(seed * 31 + 5), pop, normal)
    scenarios = []
    for build, days_ago, vn_hour in SCENARIOS:
        ctx.anchor_at = history_anchor(now, days_ago, vn_hour)
        scenarios.append(build(ctx))
    # Cảnh báo sai điển hình rải đều lịch sử (khoảng 1–2 ngày một lần), để hàng đợi và biểu đồ
    # giống vận hành thật; seed quy trình demo sẽ đóng chúng với lý do nghiệp vụ.
    spacing = random.Random(seed + 3)
    days_ago = days - 2.0
    index = 0
    while days_ago > 0.25:
        ctx.anchor_at = history_anchor(now, days_ago, spacing.randint(8, 21))
        scenarios.append(BACKGROUND_FALSE_POSITIVES[index % len(BACKGROUND_FALSE_POSITIVES)](ctx))
        index += 1
        days_ago -= spacing.uniform(1.0, 2.0)

    transactions = normal + [t for s in scenarios for t in s.transactions]
    latency = random.Random(seed + 99)
    seen = set()
    for t in transactions:
        # Độ trễ nguồn → hệ thống giám sát giao dịch và phát hiện gian lận: 0,25–2,5 giây.
        t.received_at = min(t.occurred_at + timedelta(milliseconds=latency.randint(250, 2500)), now)
        while t.idempotency_key in seen:
            t.idempotency_key += str(latency.randint(0, 9))
        seen.add(t.idempotency_key)
    transactions = [t for t in transactions if t.occurred_at <= now]
    transactions.sort(key=lambda t: (t.received_at, t.occurred_at))
    return Dataset(seed=seed, now=now, population=pop, transactions=transactions, scenarios=scenarios,
                   auth_events=[a for s in scenarios for a in s.auth_events],
                   watchlist=[w for s in scenarios for w in s.watchlist])


# ---------------------------------------------------------------------------
# Nạp dữ liệu nguồn bằng COPY
# ---------------------------------------------------------------------------
def dsn() -> str:
    return settings.database_url.replace('postgresql+psycopg2://', 'postgresql://')


def _copy(cur, table: str, columns: list[str], rows) -> int:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    count = 0
    for row in rows:
        writer.writerow(['' if value is None else value for value in row])
        count += 1
    buffer.seek(0)
    cur.copy_expert(f'COPY {table} ({", ".join(columns)}) FROM STDIN WITH (FORMAT csv)', buffer)
    return count


def load_dataset(ds: Dataset) -> dict[str, UUID]:
    """Nạp dữ liệu nguồn; trả về idempotency_key -> transaction_id."""
    rng = random.Random(ds.seed + 404)
    parties = sorted(ds.parties, key=lambda p: p.onboarded_at)
    owners = ds.owner_of()
    account_ids, customer_rows, account_rows = {}, [], []
    for p in parties:
        p.customer_id = seeded_uuid7(rng, p.onboarded_at)
        customer_rows.append((p.customer_id, p.customer_type, p.full_name, p.date_of_birth, p.occupation,
                              p.phone_number, p.email, p.province_code, 'VN', p.risk_level, p.kyc_verified,
                              True, p.onboarded_at.isoformat()))
        for a in p.accounts():
            account_ids[a.account_number] = seeded_uuid7(rng, a.opened_at)
            account_rows.append((account_ids[a.account_number], a.account_number, p.customer_id, a.account_type,
                                 'VND', a.status, a.opened_at.isoformat()))

    # Thiết bị: đăng ký trước của khách hàng + thiết bị xuất hiện lần đầu trong giao dịch.
    specs, bindings = {}, {}
    for p in parties:
        for d in p.devices:
            specs[d.fingerprint] = d
            bindings[(p.customer_id, d.fingerprint)] = [d.registered_at, d.registered_at, True]
    for t in ds.transactions:
        if t.device is None:
            continue
        specs.setdefault(t.device.fingerprint, t.device)
        key = (owners[t.source].customer_id, t.device.fingerprint)
        if key not in bindings:
            bindings[key] = [t.occurred_at, t.occurred_at, False]
        else:
            bindings[key][0] = min(bindings[key][0], t.occurred_at)
            bindings[key][1] = max(bindings[key][1], t.occurred_at)
    device_first, device_last = {}, {}
    for (_cid, fp), (first, last, _trusted) in bindings.items():
        device_first[fp] = min(first, device_first.get(fp, first))
        device_last[fp] = max(last, device_last.get(fp, last))
    device_ids = {fp: seeded_uuid7(rng, device_first[fp]) for fp in sorted(device_first, key=device_first.get)}

    tx_ids, tx_rows, job_rows = {}, [], []
    hold = (ds.now + timedelta(days=1)).isoformat()   # worker thật không nhặt job trong lúc nạp
    for t in ds.transactions:
        txid = seeded_uuid7(rng, t.received_at)
        tx_ids[t.idempotency_key] = txid
        tx_rows.append((txid, t.idempotency_key, t.transaction_type, t.channel, t.amount, 'VND', t.description,
                        account_ids.get(t.source), account_ids.get(t.destination),
                        device_ids[t.device.fingerprint] if t.device else None, t.ip, t.ip_country,
                        t.occurred_at.isoformat(), t.received_at.isoformat(), 'PENDING'))
        job_rows.append((txid, 'READY', 0, 0, hold, t.received_at.isoformat()))

    with psycopg2.connect(dsn()) as conn, conn.cursor() as cur:
        cur.execute('SELECT count(*) FROM customers')
        if cur.fetchone()[0]:
            raise RuntimeError('Database đã có dữ liệu khách hàng; dùng reset_demo_db để làm lại từ đầu')
        _copy(cur, 'customers', ['customer_id', 'customer_type', 'full_name', 'date_of_birth', 'occupation',
                                 'phone_number', 'email', 'province_code', 'country_code', 'risk_level',
                                 'kyc_verified', 'is_active', 'onboarded_at'], customer_rows)
        _copy(cur, 'accounts', ['account_id', 'account_number', 'customer_id', 'account_type', 'currency',
                                'status', 'opened_at'], account_rows)
        _copy(cur, 'devices', ['device_id', 'device_fingerprint', 'device_type', 'os_name', 'first_seen_at',
                               'last_seen_at'],
              ((device_ids[fp], fp, specs[fp].device_type, specs[fp].os_name, device_first[fp].isoformat(),
                device_last[fp].isoformat()) for fp in device_ids))
        _copy(cur, 'customer_devices', ['customer_id', 'device_id', 'first_seen_at', 'last_seen_at', 'is_trusted'],
              ((cid, device_ids[fp], first.isoformat(), last.isoformat(), trusted)
               for (cid, fp), (first, last, trusted) in bindings.items()))
        _copy(cur, 'transactions', ['transaction_id', 'idempotency_key', 'transaction_type', 'channel', 'amount',
                                    'currency', 'description', 'source_account_id', 'destination_account_id',
                                    'device_id', 'ip_address', 'ip_country_code', 'occurred_at', 'received_at',
                                    'status'], tx_rows)
        _copy(cur, 'transaction_jobs', ['transaction_id', 'status', 'attempts', 'generation', 'available_at',
                                        'updated_at'], job_rows)
        _copy(cur, 'auth_events', ['auth_event_id', 'source_event_id', 'account_id', 'event_type', 'occurred_at',
                                   'received_at'],
              ((seeded_uuid7(rng, a.occurred_at), a.event_id, account_ids[a.account_number], a.event_type,
                a.occurred_at.isoformat(), (a.occurred_at + timedelta(seconds=1)).isoformat())
               for a in ds.auth_events))
        _copy(cur, 'watchlist', ['watchlist_id', 'entity_type', 'entity_value', 'source', 'reason', 'is_active',
                                 'effective_from'],
              ((seeded_uuid7(rng, w.effective_from), w.entity_type, w.entity_value, w.source, w.reason, True,
                w.effective_from.isoformat()) for w in ds.watchlist))
    return tx_ids


# ---------------------------------------------------------------------------
# Chấm điểm song song bằng đúng pipeline của worker
# ---------------------------------------------------------------------------
def _evaluate_chunk(items):
    from app.db.session import SessionLocal
    from app.monitoring import system_config
    from app.monitoring.pipeline import evaluate_transaction
    done = alerts = 0
    with SessionLocal() as db:
        threshold = system_config.get_alert_threshold(db)
        for txid, stamp in items:
            evaluated_at = datetime.fromisoformat(stamp)
            result = evaluate_transaction(db, UUID(txid), threshold, evaluated_at=evaluated_at)
            db.execute(text("""UPDATE transaction_jobs SET status='DONE', attempts=1,
                               available_at=:at, updated_at=:at WHERE transaction_id=:id"""),
                       {'at': evaluated_at, 'id': txid})
            db.commit()
            done += 1
            alerts += bool(result.get('alert_created'))
    return done, alerts


def evaluate(ds: Dataset, tx_ids: dict[str, UUID], workers: int = 4) -> dict:
    rng = random.Random(ds.seed + 7)
    items = [(str(tx_ids[t.idempotency_key]),
              min(t.received_at + timedelta(milliseconds=rng.randint(40, 600)), ds.now).isoformat())
             for t in ds.transactions]
    chunk_count = max(workers * 8, len(items) // 250)
    chunks = [items[i::chunk_count] for i in range(chunk_count)]
    started, done, alerts = time.monotonic(), 0, 0
    if workers <= 1:
        results = map(_evaluate_chunk, chunks)
        for d, a in results:
            done, alerts = done + d, alerts + a
    else:
        with get_context('spawn').Pool(workers) as pool:
            for d, a in pool.imap_unordered(_evaluate_chunk, chunks):
                done, alerts = done + d, alerts + a
                print(f'  chấm điểm {done}/{len(items)} giao dịch · {alerts} cảnh báo', flush=True)
    return {'evaluated': done, 'alerts': alerts, 'seconds': round(time.monotonic() - started, 1)}


def verify(ds: Dataset, tx_ids: dict[str, UUID]) -> list[dict]:
    """Đối chiếu nhãn kịch bản với kết quả thật của rule engine."""
    from app.db.session import SessionLocal
    from app.db.models import Alert, Transaction, TransactionRuleMatch
    rows = []
    with SessionLocal() as db:
        for s in ds.scenarios:
            for t in s.transactions:
                if not t.label:
                    continue
                txid = tx_ids[t.idempotency_key]
                tx = db.get(Transaction, txid)
                codes = sorted(db.scalars(select(TransactionRuleMatch.rule_code)
                                          .where(TransactionRuleMatch.transaction_id == txid)))
                alert = db.scalar(select(Alert).where(Alert.transaction_id == txid))
                ok = (s.expected_rules <= set(codes) and alert is not None) if s.expected_rules else alert is None
                rows.append({'scenario': s.code, 'title': s.title, 'expected_rules': sorted(s.expected_rules),
                             'matched_rules': codes, 'transaction_ref': tx.transaction_ref,
                             'risk_score': float(tx.risk_score), 'risk_level': tx.risk_level,
                             'regulatory_flags': list(tx.regulatory_flags), 'alert_code': alert.alert_code if alert else None,
                             'ok': ok})
    LABELS_FILE.parent.mkdir(parents=True, exist_ok=True)
    LABELS_FILE.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    return rows


def print_report(rows: list[dict]) -> bool:
    all_ok = all(r['ok'] for r in rows)
    background = [r for r in rows if r['scenario'].startswith('FP-')]
    if background:
        print(f"  Cảnh báo sai nền: {sum(r['ok'] for r in background)}/{len(background)} tạo cảnh báo như kỳ vọng")
    for r in rows:
        if r['scenario'].startswith('FP-') and r['ok']:
            continue
        mark = 'OK ' if r['ok'] else 'LỖI'
        print(f"  [{mark}] {r['scenario']:<24} kỳ vọng {','.join(r['expected_rules']) or '(không cảnh báo)':<10} "
              f"khớp {','.join(r['matched_rules']) or '-':<28} điểm {r['risk_score']:>6} "
              f"{r['alert_code'] or ''} {' '.join(r['regulatory_flags'])}")
    return all_ok


def main():
    parser = argparse.ArgumentParser(description='Sinh và nạp lịch sử giao dịch demo vào database trống')
    parser.add_argument('--customers', type=int, default=1000)
    parser.add_argument('--days', type=int, default=30)
    parser.add_argument('--seed', type=int, default=20260911)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    ds = build_dataset(args.seed, args.customers, args.days)
    print(f'Sinh {len(ds.parties)} khách hàng, {len(ds.transactions)} giao dịch, {len(ds.scenarios)} kịch bản')
    tx_ids = load_dataset(ds)
    print(evaluate(ds, tx_ids, args.workers))
    print_report(verify(ds, tx_ids))


if __name__ == '__main__':
    main()
