"""Normal (legitimate) transaction behaviour for the synthetic population.

Rates, amounts and timings are demo assumptions tuned to look plausible for a
Vietnamese retail bank; the only legal constants used are the e-wallet monthly
limit (Thông tư 40/2024/TT-NHNN) and the NAPAS 247 per-transfer ceiling.
"""
import math
import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.core import regulatory
from database.generators.model import Party, TxSpec
from database.generators.population import Population
from database.generators.vn_reference import (
    BILL_LABEL, BILLERS, HOUR_WEIGHTS, MERCHANT_KINDS, P2P_DESCRIPTIONS, ascii_fold,
)

VN = ZoneInfo('Asia/Ho_Chi_Minh')

# Tần suất trung bình mỗi tháng theo chân dung khách hàng (giả định demo).
RATES = {
    'office':    dict(p2p=6, qr=22, card=3, topup=2, atm=2),
    'factory':   dict(p2p=4, qr=12, card=0.3, topup=1, atm=3.5),
    'student':   dict(p2p=5, qr=26, card=0, topup=3, atm=1),
    'teacher':   dict(p2p=5, qr=14, card=2, topup=1, atm=2.5),
    'trader':    dict(p2p=8, qr=10, card=1, topup=1, atm=2, cash_deposit=4),
    'engineer':  dict(p2p=7, qr=25, card=6, topup=2, atm=1),
    'retiree':   dict(p2p=2, qr=9, card=0.5, topup=0.3, atm=3),
    'driver':    dict(p2p=5, qr=15, card=0.2, topup=2, atm=3, wallet_withdraw=2),
    'freelance': dict(p2p=6, qr=18, card=2, topup=2, atm=2),
    'doctor':    dict(p2p=6, qr=18, card=5, topup=1, atm=1.5),
}
ATM_AMOUNTS = [(500_000, 12), (1_000_000, 22), (1_500_000, 8), (2_000_000, 20), (3_000_000, 14),
               (4_000_000, 6), (5_000_000, 18)]   # bội số 100.000; 5 triệu/lần là hạn mức ATM phổ biến (tuỳ ngân hàng)
TOPUP_AMOUNTS = [(100_000, 20), (200_000, 25), (300_000, 10), (500_000, 25), (1_000_000, 15), (2_000_000, 5)]
SOURCE_PREFIX = {'MOBILE_BANKING': 'MBK', 'INTERNET_BANKING': 'IBK', 'EWALLET_APP': 'EWL', 'ATM': 'ATM',
                 'COUNTER': 'CTR', 'POS': 'POS', 'ECOMMERCE': 'ECM'}


def round_to(value: float, step: int) -> int:
    return max(step, int(round(value / step)) * step)


def poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def short_name(party: Party) -> str:
    return party.full_name.replace('Hộ kinh doanh ', '').replace('Công ty ', '')


class TxFactory:
    """Dựng TxSpec với idempotency key, thiết bị và IP nhất quán theo khách hàng."""

    def __init__(self, rng: random.Random):
        self.rng = rng

    def idempotency_key(self, channel: str, moment: datetime) -> str:
        return f'{SOURCE_PREFIX[channel]}-{moment.astimezone(VN):%y%m%d}-{self.rng.randrange(10**11):011d}'

    def digital(self, party: Party, channel: str):
        if channel == 'INTERNET_BANKING' and party.web():
            return party.web(), party.home_ip
        device = party.mobile() or party.web()
        ip = party.mobile_ip if self.rng.random() < 0.75 else party.home_ip
        return device, ip

    def make(self, moment, tx_type, channel, amount, source, destination, description=None, *,
             party: Party | None = None, device=None, ip=None, ip_country=None, label=None) -> TxSpec:
        if party is not None and channel in ('MOBILE_BANKING', 'INTERNET_BANKING', 'EWALLET_APP') and device is None:
            device, ip = self.digital(party, channel)
        if ip is not None and ip_country is None:
            ip_country = 'VN'
        return TxSpec(occurred_at=moment, transaction_type=tx_type, channel=channel, amount=int(amount),
                      source=source, destination=destination, description=description, device=device, ip=ip,
                      ip_country=ip_country, label=label, idempotency_key=self.idempotency_key(channel, moment))


class NormalBehavior:
    def __init__(self, population: Population, rng: random.Random):
        self.pop = population
        self.rng = rng
        self.factory = TxFactory(rng)
        self.wallet_month_total: dict[tuple[str, str], int] = defaultdict(int)
        kinds = {k[0]: k for k in MERCHANT_KINDS}
        self.merchant_weights = [kinds[m.merchant_kind][4] for m in population.merchants]
        self.billers = {p.biller_kind: p for p in population.billers}
        self.bill_ranges = {kind: (lo, hi) for kind, _name, lo, hi in BILLERS}
        self.merchant_ranges = {k[0]: (k[2], k[3]) for k in MERCHANT_KINDS}
        # Hoá đơn định kỳ của từng hộ: (loại, ngày trong tháng)
        self.bill_plan = {}
        for person in population.individuals:
            plan = []
            for kind, share in (('ELECTRICITY', .6), ('WATER', .5), ('INTERNET', .55), ('MOBILE', .4), ('TV', .15)):
                if person.persona != 'student' and self.rng.random() < share:
                    plan.append((kind, self.rng.randint(5, 20)))
            self.bill_plan[person.key] = plan
        self.salary_day = {e.key: self.rng.choice([5, 5, 10, 10, 15]) for e in population.employers}

    # ------------------------------------------------------------------ time helpers
    def at_hour(self, day_vn: datetime, hours=None, weights=None) -> datetime:
        hour = self.rng.choices(hours or range(24), weights=weights or HOUR_WEIGHTS)[0]
        local = day_vn.replace(hour=hour, minute=self.rng.randrange(60), second=self.rng.randrange(60),
                               microsecond=self.rng.randrange(10**6))
        return local.astimezone(timezone.utc)

    def lognormal(self, median: float, sigma: float = 0.6) -> float:
        return median * math.exp(self.rng.gauss(0, sigma))

    # ------------------------------------------------------------------ one-off events (also used by live stream)
    def p2p(self, person: Party, moment: datetime) -> TxSpec | None:
        if not person.contacts:
            return None
        receiver = self.rng.choice(person.contacts)
        if receiver.bank.opened_at > moment:
            return None
        large = self.rng.random() < 0.06
        base = self.lognormal(max(person.income, 3_000_000) * (0.25 if large else 0.04))
        amount = round_to(min(base, 50_000_000), 100_000 if base > 1_000_000 else 10_000)
        template = self.rng.choice(P2P_DESCRIPTIONS).format(month=moment.astimezone(VN).month)
        channel = 'INTERNET_BANKING' if person.web() and self.rng.random() < 0.2 else 'MOBILE_BANKING'
        return self.factory.make(moment, 'TRANSFER', channel, amount, person.bank.account_number,
                                 receiver.bank.account_number,
                                 f'{ascii_fold(person.full_name).upper()} {template}', party=person)

    def qr(self, person: Party, moment: datetime) -> TxSpec | None:
        merchant = self.rng.choices(self.pop.merchants, weights=self.merchant_weights)[0]
        lo, hi = self.merchant_ranges[merchant.merchant_kind]
        amount = round_to(math.exp(self.rng.uniform(math.log(lo), math.log(hi))), 1_000)
        month = moment.astimezone(VN).strftime('%Y-%m')
        use_wallet = person.wallet and person.wallet.opened_at <= moment and self.rng.random() < 0.45 and \
            self.wallet_month_total[(person.wallet.account_number, month)] + amount <= regulatory.EWALLET_MONTHLY_LIMIT_VND
        if use_wallet:
            self.wallet_month_total[(person.wallet.account_number, month)] += amount
            source, channel = person.wallet.account_number, 'EWALLET_APP'
        else:
            source, channel = person.bank.account_number, 'MOBILE_BANKING'
        return self.factory.make(moment, 'QR_PAYMENT', channel, amount, source, merchant.bank.account_number,
                                 f'TT QR {ascii_fold(short_name(merchant))}', party=person)

    def card(self, person: Party, moment: datetime) -> TxSpec | None:
        if not person.card or person.card.opened_at > moment:
            return None
        pool = [m for m in self.pop.merchants if m.merchant_kind in ('RESTAURANT', 'FASHION', 'ELECTRONICS', 'MART', 'FUEL')]
        merchant = self.rng.choice(pool or self.pop.merchants)
        lo, hi = self.merchant_ranges[merchant.merchant_kind]
        amount = round_to(math.exp(self.rng.uniform(math.log(lo), math.log(hi))), 1_000)
        channel = 'POS' if self.rng.random() < 0.7 else 'ECOMMERCE'
        return self.factory.make(moment, 'CARD_PAYMENT', channel, amount, person.card.account_number,
                                 merchant.bank.account_number, f'Thanh toan the tai {ascii_fold(short_name(merchant))}')

    def topup(self, person: Party, moment: datetime) -> TxSpec | None:
        if not person.wallet or person.wallet.opened_at > moment:
            return None
        amount = self.rng.choices(*zip(*TOPUP_AMOUNTS))[0]
        month = moment.astimezone(VN).strftime('%Y-%m')
        if self.wallet_month_total[(person.wallet.account_number, month)] + amount > regulatory.EWALLET_MONTHLY_LIMIT_VND:
            return None
        return self.factory.make(moment, 'WALLET_TOPUP', 'MOBILE_BANKING', amount, person.bank.account_number,
                                 person.wallet.account_number, 'Nap tien vao vi dien tu', party=person)

    def wallet_withdraw(self, person: Party, moment: datetime) -> TxSpec | None:
        if not person.wallet or person.wallet.opened_at > moment:
            return None
        amount = round_to(self.lognormal(1_200_000, 0.5), 50_000)
        return self.factory.make(moment, 'WALLET_WITHDRAW', 'EWALLET_APP', amount, person.wallet.account_number,
                                 person.bank.account_number, 'Rut tien tu vi ve tai khoan', party=person)

    def atm(self, person: Party, moment: datetime) -> TxSpec:
        amount = self.rng.choices(*zip(*ATM_AMOUNTS))[0]
        return self.factory.make(moment, 'CASH_WITHDRAWAL', 'ATM', amount, person.bank.account_number, None,
                                 'Rut tien mat tai ATM')

    def cash_deposit(self, person: Party, moment: datetime, lo=5_000_000, hi=60_000_000) -> TxSpec:
        amount = round_to(math.exp(self.rng.uniform(math.log(lo), math.log(hi))), 100_000)
        return self.factory.make(moment, 'CASH_DEPOSIT', 'COUNTER', amount, None, person.bank.account_number,
                                 'Nop tien mat tai quay')

    def random_retail_event(self, person: Party, moment: datetime) -> TxSpec | None:
        """Một giao dịch bán lẻ ngẫu nhiên theo tỉ trọng tần suất — dùng cho luồng live."""
        rates = RATES[person.persona] if person.persona in RATES else RATES['office']
        kind = self.rng.choices(list(rates), weights=list(rates.values()))[0]
        return getattr(self, kind)(person, moment)

    # ------------------------------------------------------------------ history
    def generate(self, start: datetime, end: datetime) -> list[TxSpec]:
        out: list[TxSpec] = []
        day = start.astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
        while day < end.astimezone(VN):
            out.extend(self._day(day))
            day += timedelta(days=1)
        return [t for t in out if start <= t.occurred_at < end]

    def _day(self, day_vn: datetime) -> list[TxSpec]:
        out = []
        dom = day_vn.day
        month_label = day_vn.strftime('%m/%Y')
        for person in self.pop.individuals:
            if person.bank.opened_at > day_vn:
                continue
            for kind, monthly in RATES[person.persona].items():
                for _ in range(poisson(self.rng, monthly / 30)):
                    tx = getattr(self, kind)(person, self.at_hour(day_vn))
                    if tx:
                        out.append(tx)
            for kind, bill_day in self.bill_plan[person.key]:
                if bill_day == dom:
                    biller = self.billers[kind]
                    lo, hi = self.bill_ranges[kind]
                    amount = round_to(self.rng.uniform(lo, hi), 1_000)
                    code = self.pop.bill_code(person, kind)
                    out.append(self.factory.make(self.at_hour(day_vn), 'BILL_PAYMENT', 'MOBILE_BANKING', amount,
                                                 person.bank.account_number, biller.bank.account_number,
                                                 f'TT {BILL_LABEL[kind]} T{month_label} ma KH {code}', party=person))
            # Trợ cấp định kỳ: bố mẹ gửi cho sinh viên, con gửi cho bố mẹ hưu trí.
            if person.persona in ('student', 'retiree') and person.contacts and dom == 2 + hash(person.key) % 4:
                sender = person.contacts[0]
                amount = round_to(self.rng.uniform(2_000_000, 6_000_000), 500_000)
                note = 'gui con tien sinh hoat' if person.persona == 'student' else 'gui bo me'
                out.append(self.factory.make(self.at_hour(day_vn), 'TRANSFER', 'MOBILE_BANKING', amount,
                                             sender.bank.account_number, person.bank.account_number,
                                             f'{ascii_fold(sender.full_name).upper()} {note} T{month_label}',
                                             party=sender))
        out.extend(self._business_day(day_vn))
        return out

    def _business_day(self, day_vn: datetime) -> list[TxSpec]:
        out = []
        dom, weekday = day_vn.day, day_vn.weekday()
        month_label = day_vn.strftime('%m/%Y')
        staff_by_employer = defaultdict(list)
        for person in self.pop.individuals:
            if person.employer is not None:
                staff_by_employer[person.employer.key].append(person)
        for employer in self.pop.employers:
            staff = staff_by_employer[employer.key]
            # Lương tháng (tài xế công nghệ: quyết toán hằng tuần vào thứ Hai).
            for person in staff:
                if person.persona == 'driver':
                    if weekday == 0:
                        amount = round_to(person.income / 4 * self.rng.uniform(0.7, 1.3), 1_000)
                        out.append(self.factory.make(self.at_hour(day_vn, range(8, 12), [1] * 4), 'TRANSFER',
                                                     'INTERNET_BANKING', amount, employer.bank.account_number,
                                                     person.bank.account_number,
                                                     f'{ascii_fold(short_name(employer)).upper()} THANH TOAN CUOC XE TUAN',
                                                     party=employer))
                elif dom == self.salary_day[employer.key]:
                    amount = round_to(person.income * self.rng.uniform(0.97, 1.03), 1_000)
                    out.append(self.factory.make(self.at_hour(day_vn, range(8, 12), [1] * 4), 'TRANSFER',
                                                 'INTERNET_BANKING', amount, employer.bank.account_number,
                                                 person.bank.account_number,
                                                 f'{ascii_fold(short_name(employer)).upper()} TRA LUONG T{month_label}',
                                                 party=employer))
            # Thanh toán nhà cung cấp (buổi chiều; lương chi buổi sáng).
            for _ in range(poisson(self.rng, 4 / 30)):
                supplier = self.rng.choice([e for e in self.pop.employers if e is not employer])
                amount = round_to(self.lognormal(60_000_000, 0.8), 100_000)
                amount = min(amount, int(regulatory.NAPAS_FAST_TRANSFER_LIMIT_VND) - 100_000)
                out.append(self.factory.make(self.at_hour(day_vn, range(13, 18), [1] * 5), 'TRANSFER',
                                             'INTERNET_BANKING', amount, employer.bank.account_number,
                                             supplier.bank.account_number,
                                             f'Thanh toan tien hang HD {self.rng.randrange(10**6):06d}',
                                             party=employer))
        for merchant in self.pop.merchants:
            # Nộp tiền mặt doanh thu cuối ngày; nhập hàng nhỏ lẻ gần như hằng ngày.
            for _ in range(poisson(self.rng, 2.5 / 7)):
                out.append(self.cash_deposit(merchant, self.at_hour(day_vn, range(17, 21), [1] * 4),
                                             8_000_000, 90_000_000))
            if self.rng.random() < 0.4:
                supplier = self.rng.choice(self.pop.employers)
                amount = round_to(self.lognormal(4_500_000, 0.5), 50_000)
                out.append(self.factory.make(self.at_hour(day_vn, range(13, 17), [1] * 4), 'TRANSFER',
                                             'MOBILE_BANKING', amount, merchant.bank.account_number,
                                             supplier.bank.account_number,
                                             f'Thanh toan nhap hang ngay {day_vn:%d/%m}', party=merchant))
        return out
