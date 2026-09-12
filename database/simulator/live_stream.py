"""Continuous synthetic traffic through the system ingestion API, with scenario injection.

    python -m database.simulator.live_stream                       # key from .local/live-demo-api-key.txt
    python -m database.simulator.live_stream --scenario s04_funnel --once
    python -m database.simulator.live_stream --scenario-every 40 --delay 3

The simulator plays the role of the core-banking / digital-channel source: it
knows its own customers (read from the database) and sends every transaction
and authentication event to POST /transactions and POST /auth-events. Scores,
alerts and rule matches are produced by the application worker, never by this script.
"""
import argparse
import os
import random
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.db.models import Account, Customer, CustomerDevice, Device, Transaction, Watchlist
from database import REPO_ROOT
from database.generators.behavior import NormalBehavior
from database.generators.model import AccountSpec, DeviceSpec, Party
from database.generators.scenarios import BY_CODE, SCENARIOS, ScenarioContext
from database.generators.vn_reference import BILLERS, MERCHANT_KINDS, PERSONAS

DEFAULT_KEY_FILE = REPO_ROOT / '.local' / 'live-demo-api-key.txt'
LIVE_SPAN_SECONDS = 120
OCCUPATION_TO_PERSONA = {label: key for key, (label, *_rest) in PERSONAS.items()}
MERCHANT_LABELS = {template.split(' {')[0]: kind for kind, template, *_ in MERCHANT_KINDS}
BILLER_BY_NAME = {name: kind for kind, name, *_ in BILLERS}


class SkipScenario(Exception):
    pass


class LivePopulation:
    """Cùng giao diện với Population cho NormalBehavior, dựng từ dữ liệu trong CSDL."""

    def __init__(self, db, rng: random.Random):
        self.rng = rng
        self.individuals, self.employers, self.merchants, self.billers = [], [], [], []
        self.reserved_new, self.watchlisted = [], []
        self.bill_codes = {}
        now = datetime.now(timezone.utc)
        accounts = defaultdict(list)
        for acc in db.scalars(select(Account).where(Account.status == 'ACTIVE')):
            accounts[acc.customer_id].append(acc)
        devices = defaultdict(list)
        for binding, device in db.execute(select(CustomerDevice, Device).join(Device)
                                          .where(CustomerDevice.is_trusted.is_(True))):
            devices[binding.customer_id].append(DeviceSpec(device.device_fingerprint, device.device_type,
                                                           device.os_name or '', binding.first_seen_at))
        last_ip = dict(db.execute(
            select(Transaction.source_account_id, Transaction.ip_address)
            .where(Transaction.ip_address.isnot(None))
            .distinct(Transaction.source_account_id)
            .order_by(Transaction.source_account_id, Transaction.occurred_at.desc())).all())
        outbound = dict(db.execute(select(Transaction.source_account_id, func.count())
                                   .where(Transaction.occurred_at >= now - timedelta(days=30))
                                   .group_by(Transaction.source_account_id)).all())
        active = {row[0] for row in db.execute(select(Transaction.source_account_id).distinct())}
        active |= {row[0] for row in db.execute(select(Transaction.destination_account_id).distinct())}
        listed = set(db.scalars(select(Watchlist.entity_value).where(
            Watchlist.entity_type == 'ACCOUNT', Watchlist.is_active.is_(True))))

        for cus in db.scalars(select(Customer).where(Customer.is_active.is_(True))):
            party = Party(key=cus.customer_code, customer_type=cus.customer_type, full_name=cus.full_name,
                          persona='office', occupation=cus.occupation, province_code=cus.province_code or '79',
                          risk_level=cus.risk_level, onboarded_at=cus.onboarded_at, customer_id=cus.customer_id)
            for acc in accounts[cus.customer_id]:
                spec = AccountSpec(acc.account_number, acc.account_type, acc.opened_at)
                setattr(party, {'BANK': 'bank', 'EWALLET': 'wallet', 'CARD': 'card'}[acc.account_type], spec)
            if party.bank is None:
                continue
            party.devices = devices[cus.customer_id]
            bank_id = next(a.account_id for a in accounts[cus.customer_id] if a.account_type == 'BANK')
            ip = str(last_ip[bank_id]) if bank_id in last_ip else f'198.51.100.{rng.randint(1, 254)}'
            party.home_ip = party.mobile_ip = ip
            party.outbound_count = outbound.get(bank_id, 0)
            if cus.customer_type == 'BUSINESS':
                if cus.full_name in BILLER_BY_NAME:
                    party.persona, party.biller_kind = 'biller', BILLER_BY_NAME[cus.full_name]
                    self.billers.append(party)
                elif cus.full_name.startswith('Hộ kinh doanh'):
                    party.persona = 'merchant'
                    party.merchant_kind = MERCHANT_LABELS.get(cus.occupation, 'GROCERY')
                    self.merchants.append(party)
                else:
                    party.persona = 'employer'
                    self.employers.append(party)
                continue
            party.persona = OCCUPATION_TO_PERSONA.get(cus.occupation, 'office')
            low, high = PERSONAS[party.persona][2:4]
            party.income = (low + high) // 2
            if party.bank.account_number in listed:
                self.watchlisted.append(party)
            elif bank_id not in active and now - party.bank.opened_at < timedelta(days=25):
                self.reserved_new.append(party)
            else:
                self.individuals.append(party)
        by_province = defaultdict(list)
        for person in self.individuals:
            by_province[person.province_code].append(person)
        for person in self.individuals:
            pool = by_province[person.province_code] if len(by_province[person.province_code]) > 5 else self.individuals
            person.contacts = [p for p in rng.sample(pool, min(4, len(pool))) if p is not person]

    def bill_code(self, party, kind):
        return self.bill_codes.setdefault((party.key, kind), f'PE{self.rng.randrange(10**10):010d}')


class LiveContext(ScenarioContext):
    def __init__(self, rng, pop: LivePopulation):
        super().__init__(rng)
        self.pop = pop

    def pick(self, personas=None, *, predicate=None):
        pool = [p for p in self.pop.individuals if p.key not in self.used
                and (personas is None or p.persona in personas) and (predicate is None or predicate(p))]
        if not pool:
            raise SkipScenario(f'không có khách hàng phù hợp ({personas})')
        party = self.rng.choice(pool)
        self.used.add(party.key)
        return party

    def pick_business(self, persona):
        pool = {'employer': self.pop.employers, 'merchant': self.pop.merchants, 'biller': self.pop.billers}[persona]
        free = [p for p in pool if p.key not in self.used] or pool
        if not free:
            raise SkipScenario(f'không có doanh nghiệp loại {persona}')
        party = self.rng.choice(free)
        if persona != 'biller':
            self.used.add(party.key)
        return party

    def new_party(self, persona, *, days_old, reason, watchlisted=False):
        if watchlisted:
            pool = [p for p in self.pop.watchlisted if p.key not in self.used]
        elif persona == 'mule_new':
            pool = [p for p in self.pop.reserved_new if p.key not in self.used]
        else:
            pool = [p for p in self.pop.individuals if p.key not in self.used and p.outbound_count < 20]
        if not pool:
            raise SkipScenario('không còn tài khoản phù hợp cho vai trò tài khoản nhận tiền của kịch bản')
        party = self.rng.choice(pool)
        self.used.add(party.key)
        return party


class Sender:
    def __init__(self, base_url: str, api_key: str):
        self.client = httpx.Client(base_url=base_url.rstrip('/'), headers={'x-api-key': api_key}, timeout=10)

    def transaction(self, tx) -> str:
        res = self.client.post('/transactions', json=tx.payload())
        if res.status_code != 202:
            return f'[{res.status_code}] {res.text[:200]}'
        body = res.json()
        return f"{body['transaction_ref']} {tx.transaction_type:<15} {tx.amount:>14,} VND".replace(',', '.')

    def auth_event(self, event) -> str:
        res = self.client.post('/auth-events', json={'event_id': str(event.event_id),
                                                     'account_number': event.account_number,
                                                     'occurred_at': event.occurred_at.isoformat(),
                                                     'event_type': event.event_type})
        return f'auth {event.event_type} {event.account_number} → {res.status_code}'


def play_scenario(name, ctx: LiveContext, sender: Sender):
    build = BY_CODE[name]
    ctx.used.clear()
    ctx.fixed_moments.clear()
    ctx.anchor_at = datetime.now(timezone.utc)
    result = build(ctx)
    fixed = ctx.fixed_moments
    moments = [t.occurred_at for t in result.transactions if t.occurred_at not in fixed]
    moments += [a.occurred_at for a in result.auth_events]
    low, high = min(moments), max(moments)
    factor = min(1.0, LIVE_SPAN_SECONDS / max((high - low).total_seconds(), 1))
    start = datetime.now(timezone.utc) + timedelta(seconds=2)

    def remap(moment):
        return moment if moment in fixed else start + (moment - low) * factor

    steps = [(remap(t.occurred_at), 'tx', t) for t in result.transactions]
    steps += [(remap(a.occurred_at), 'auth', a) for a in result.auth_events]
    steps.sort(key=lambda s: s[0])
    print(f'▶ Kịch bản {result.code}: {result.title} ({len(steps)} bước)')
    for moment, kind, item in steps:
        wait = (moment - datetime.now(timezone.utc)).total_seconds()
        if wait > 0:
            time.sleep(wait)
        # Nguồn chỉ báo sự kiện đã xảy ra: không gửi mốc tương lai kể cả khi đồng hồ hệ thống
        # bị chỉnh lùi trong lúc chờ (máy ảo Docker đồng bộ giờ) — API sẽ từ chối với 422.
        item.occurred_at = min(moment, datetime.now(timezone.utc))
        if kind == 'tx':
            item.idempotency_key = ctx.factory.idempotency_key(item.channel, moment)
            print(f'   {sender.transaction(item)}{"  ← " + item.label if item.label else ""}')
        else:
            print(f'   {sender.auth_event(item)}')


def main():
    parser = argparse.ArgumentParser(description='Nguồn giao dịch live cho hệ thống giám sát giao dịch và phát hiện gian lận (qua API ingestion thật)')
    parser.add_argument('--base-url', default=os.environ.get('TMFD_API_URL', 'http://127.0.0.1:8001'))
    parser.add_argument('--api-key', default=os.environ.get('TMFD_INGESTION_API_KEY'))
    parser.add_argument('--api-key-file', type=Path, default=DEFAULT_KEY_FILE)
    parser.add_argument('--delay', type=float, default=4.2, help='Giây giữa hai giao dịch thường')
    parser.add_argument('--scenario-every', type=int, default=60,
                        help='Chèn một kịch bản ngẫu nhiên sau mỗi N giao dịch thường (0 = tắt)')
    parser.add_argument('--scenario', choices=sorted(BY_CODE), help='Phát một kịch bản cụ thể ngay khi bắt đầu')
    parser.add_argument('--once', action='store_true', help='Chỉ phát --scenario rồi thoát')
    parser.add_argument('--seed', type=int, default=None)
    args = parser.parse_args()

    api_key = args.api_key or (args.api_key_file.read_text(encoding='utf-8').strip()
                               if args.api_key_file.exists() else None)
    if not api_key:
        parser.error('Cần --api-key, TMFD_INGESTION_API_KEY hoặc tệp .local/live-demo-api-key.txt')
    rng = random.Random(args.seed)
    with SessionLocal() as db:
        pop = LivePopulation(db, rng)
    if not pop.individuals or not pop.merchants:
        sys.exit('Database chưa có dữ liệu demo — chạy python -m database.scripts.reset_demo_db trước')
    behavior = NormalBehavior(pop, rng)
    ctx = LiveContext(rng, pop)
    sender = Sender(args.base_url, api_key)
    print(f'Live simulator → {args.base_url}: {len(pop.individuals)} khách hàng, mỗi {args.delay:g}s một giao dịch')

    if args.scenario:
        try:
            play_scenario(args.scenario, ctx, sender)
        except SkipScenario as exc:
            print(f'Bỏ qua kịch bản: {exc}')
        if args.once:
            return
    sent = 0
    names = [fn.__name__ for fn, *_ in SCENARIOS]
    try:
        while True:
            person = rng.choice(pop.individuals)
            tx = behavior.random_retail_event(person, datetime.now(timezone.utc) - timedelta(milliseconds=80))
            if tx is not None:
                sent += 1
                print(f'[{sent}] {sender.transaction(tx)}')
            if args.scenario_every and sent and sent % args.scenario_every == 0:
                try:
                    play_scenario(rng.choice(names), ctx, sender)
                except SkipScenario as exc:
                    print(f'Bỏ qua kịch bản: {exc}')
            time.sleep(args.delay)
    except KeyboardInterrupt:
        print(f'\nDừng sau {sent} giao dịch thường.')


if __name__ == '__main__':
    main()
