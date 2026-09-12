"""Deterministic synthetic customer base of a (fictional) Vietnamese bank.

Individuals (~90%): salaried staff, students, small traders, retirees, gig drivers...
Businesses (~10%): employers (pay salaries, pay suppliers), household businesses
(nhận QR/thẻ, nộp tiền mặt) and billers (điện, nước, viễn thông).
"""
import hashlib
import random
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from app.core.ids import PRODUCT_BUSINESS_CURRENT, PRODUCT_CREDIT_CARD, PRODUCT_PERSONAL_CURRENT, make_account_number
from database.generators.model import AccountSpec, DeviceSpec, Party
from database.generators.vn_reference import (
    BILLERS, BUSINESS_BRANDS, BUSINESS_INDUSTRIES, GIVEN_FEMALE, GIVEN_MALE, MERCHANT_KINDS,
    MIDDLE_FEMALE, MIDDLE_MALE, MOBILE_OS, MOBILE_PREFIXES, PERSONAS, PROVINCE_WEIGHTS,
    SOUTHERN_PROVINCES, SURNAMES, WEB_OS, ascii_fold,
)

EARLIEST_ONBOARDING = datetime(2015, 1, 1, tzinfo=timezone.utc)


def weighted(rng: random.Random, pairs):
    items, weights = zip(*pairs)
    return rng.choices(items, weights=weights)[0]


class Population:
    def __init__(self, seed: int, n_customers: int, now: datetime, history_days: int = 30):
        if n_customers < 60:
            raise ValueError('Cần ít nhất 60 khách hàng để dựng đủ nhóm doanh nghiệp và kịch bản')
        self.rng = random.Random(seed)
        self.now = now
        self.history_start = now - timedelta(days=history_days)
        self.parties: list[Party] = []
        self.individuals: list[Party] = []
        self.employers: list[Party] = []
        self.merchants: list[Party] = []
        self.billers: list[Party] = []
        self._phones: set[str] = set()
        self._names: set[str] = set()
        self._serial = defaultdict(int)
        self._counter = 0
        self.bill_codes: dict[tuple[str, str], str] = {}
        self._build(n_customers)

    # ------------------------------------------------------------------ helpers
    def _key(self, prefix: str) -> str:
        self._counter += 1
        return f'{prefix}{self._counter:05d}'

    def _moment_between(self, start: datetime, end: datetime) -> datetime:
        span = (end - start).total_seconds()
        return start + timedelta(seconds=self.rng.uniform(0, max(span, 1)))

    def account_number(self, product: str, province_code: str) -> str:
        branch = '0' + province_code
        self._serial[(product, branch)] += self.rng.randint(1, 37)
        return make_account_number(product, branch, self._serial[(product, branch)])

    def phone(self) -> str:
        while True:
            number = weighted(self.rng, MOBILE_PREFIXES) + f'{self.rng.randrange(10**7):07d}'
            if number not in self._phones:
                self._phones.add(number)
                return number

    def fingerprint(self) -> str:
        return hashlib.sha256(self.rng.randbytes(32)).hexdigest()

    def device(self, device_type: str, registered_at: datetime) -> DeviceSpec:
        os_name = weighted(self.rng, MOBILE_OS if device_type == 'MOBILE' else WEB_OS)
        return DeviceSpec(self.fingerprint(), device_type, os_name, registered_at)

    def home_ip(self) -> str:
        return f'198.51.100.{self.rng.randint(1, 254)}'   # RFC 5737 — dải tài liệu, không phải IP thật

    def mobile_ip(self) -> str:
        return f'203.0.113.{self.rng.randint(1, 254)}'    # RFC 5737 — mô phỏng NAT của nhà mạng

    def province(self) -> str:
        return weighted(self.rng, PROVINCE_WEIGHTS.items())

    def person_name(self, province_code: str, female: bool | None = None) -> tuple[str, bool]:
        female = self.rng.random() < 0.5 if female is None else female
        pairs = list(SURNAMES)
        if province_code in SOUTHERN_PROVINCES:
            pairs = [(s, w * (0.35 if s in ('Hoàng', 'Vũ') else 2.2 if s in ('Huỳnh', 'Võ') else 1)) for s, w in pairs]
        surname = weighted(self.rng, pairs)
        middle = self.rng.choice(MIDDLE_FEMALE if female else MIDDLE_MALE)
        given = self.rng.choice(GIVEN_FEMALE if female else GIVEN_MALE)
        return f'{surname} {middle} {given}', female

    def email_for(self, full_name: str, birth_year: int) -> str:
        parts = ascii_fold(full_name).lower().split()
        style = self.rng.randrange(3)
        if style == 0:
            local = f'{parts[-1]}{parts[0]}{birth_year % 100:02d}'
        elif style == 1:
            local = f'{parts[-1]}.{"".join(p[0] for p in parts[:-1])}{self.rng.randint(1, 99)}'
        else:
            local = f'{"".join(parts)}{self.rng.randint(1, 999)}'
        return f'{local}@example.com'   # RFC 2606: miền dành cho ví dụ, không gửi tới hộp thư thật

    # ------------------------------------------------------------------ build
    def _build(self, n_customers: int):
        n_business = max(18, round(n_customers * 0.10))
        n_employers = max(8, n_business // 3)
        n_merchants = max(8, n_business - n_employers - len(BILLERS))
        for kind, name, _lo, _hi in BILLERS:
            self.billers.append(self._business('biller', name, industry='Dịch vụ tiện ích', biller_kind=kind,
                                               risk='LOW'))
        for _ in range(n_employers):
            self.employers.append(self._employer())
        for _ in range(n_merchants):
            self.merchants.append(self._merchant())
        for _ in range(n_customers - len(self.billers) - len(self.employers) - len(self.merchants)):
            self.individuals.append(self.individual())
        self._link_relationships()
        # Mã khách hàng được CSDL cấp theo thứ tự nạp: khách hàng lâu năm có số nhỏ hơn.
        self.parties.sort(key=lambda p: p.onboarded_at)

    def _unique_business_name(self, make) -> str:
        for _ in range(50):
            name = make()
            if name not in self._names:
                self._names.add(name)
                return name
        return f'{make()} {len(self._names)}'

    def _business(self, persona, name, *, industry, risk, merchant_kind=None, biller_kind=None,
                  device_type='WEB') -> Party:
        province = self.province()
        onboarded = self._moment_between(EARLIEST_ONBOARDING, self.history_start - timedelta(days=200))
        party = Party(key=self._key('B'), customer_type='BUSINESS', full_name=name, persona=persona,
                      occupation=industry, province_code=province, risk_level=risk, onboarded_at=onboarded,
                      phone_number=None, email=None, merchant_kind=merchant_kind, biller_kind=biller_kind)
        opened = onboarded + timedelta(days=self.rng.randint(0, 20))
        party.bank = AccountSpec(self.account_number(PRODUCT_BUSINESS_CURRENT, province), 'BANK', opened)
        party.devices.append(self.device(device_type, opened + timedelta(days=self.rng.randint(1, 30))))
        party.home_ip = self.home_ip()
        party.mobile_ip = self.mobile_ip()
        self.parties.append(party)
        return party

    def _employer(self) -> Party:
        industry = self.rng.choice(BUSINESS_INDUSTRIES)
        form = self.rng.choice(['Công ty TNHH', 'Công ty Cổ phần', 'Công ty TNHH MTV'])
        name = self._unique_business_name(lambda: f'{form} {industry} {self.rng.choice(BUSINESS_BRANDS)}')
        return self._business('employer', name, industry=industry,
                              risk=weighted(self.rng, [('LOW', 60), ('MEDIUM', 35), ('HIGH', 5)]))

    def _merchant(self) -> Party:
        kind, template, _lo, _hi, _w = self.rng.choices(MERCHANT_KINDS, weights=[m[4] for m in MERCHANT_KINDS])[0]
        province = self.province()

        def make():
            owner, _ = self.person_name(province)
            label = template.format(name=' '.join(owner.split()[-2:]))
            return f'Hộ kinh doanh {label}'
        name = self._unique_business_name(make)
        party = self._business('merchant', name, industry=template.split(' {')[0], merchant_kind=kind,
                               risk=weighted(self.rng, [('LOW', 50), ('MEDIUM', 45), ('HIGH', 5)]),
                               device_type='MOBILE')
        return party

    def individual(self, persona: str | None = None, *, onboarded_at: datetime | None = None,
                   key_prefix: str = 'C', wallet: bool | None = None) -> Party:
        persona = persona or weighted(self.rng, [(k, v[1]) for k, v in PERSONAS.items()])
        label, _w, income_lo, income_hi, age_lo, age_hi, _salaried = PERSONAS[persona]
        province = self.province()
        full_name, female = self.person_name(province)
        age = self.rng.randint(age_lo, age_hi)
        today = self.now.date()
        dob = date(today.year - age, 1, 1) + timedelta(days=self.rng.randint(0, 364))
        # Người từ đủ 15 tuổi được mở tài khoản thanh toán (Thông tư 17/2024/TT-NHNN).
        eligible_at = datetime(dob.year + 15, dob.month, min(dob.day, 28), tzinfo=timezone.utc)
        if onboarded_at is None:
            # Khách hàng nền đều mở tài khoản trước cửa sổ lịch sử; tài khoản mới là của kịch bản.
            latest = self.history_start - timedelta(days=90)
            earliest = min(max(EARLIEST_ONBOARDING, eligible_at), latest - timedelta(days=30))
            onboarded_at = self._moment_between(earliest, latest)
        income = round(self.rng.uniform(income_lo, income_hi), -5)
        risk = weighted(self.rng, [('LOW', 80), ('MEDIUM', 17), ('HIGH', 3)] if persona != 'trader'
                        else [('LOW', 45), ('MEDIUM', 45), ('HIGH', 10)])
        party = Party(key=self._key(key_prefix), customer_type='INDIVIDUAL', full_name=full_name, persona=persona,
                      occupation=label, province_code=province, risk_level=risk, onboarded_at=onboarded_at,
                      income=int(income), date_of_birth=dob, phone_number=self.phone())
        if self.rng.random() < 0.65:
            party.email = self.email_for(full_name, dob.year)
        opened = onboarded_at + timedelta(days=self.rng.randint(0, 3))
        party.bank = AccountSpec(self.account_number(PRODUCT_PERSONAL_CURRENT, province), 'BANK', opened)
        wallet_rate = {'student': 0.7, 'driver': 0.8, 'retiree': 0.15}.get(persona, 0.45)
        if wallet if wallet is not None else self.rng.random() < wallet_rate:
            party.wallet = AccountSpec(party.phone_number, 'EWALLET', opened + timedelta(days=self.rng.randint(0, 200)))
        if income >= 12_000_000 and self.rng.random() < 0.35:
            party.card = AccountSpec(self.account_number(PRODUCT_CREDIT_CARD, province), 'CARD',
                                     opened + timedelta(days=self.rng.randint(30, 400)))
        registered = opened + timedelta(days=self.rng.randint(0, 30))
        party.devices.append(self.device('MOBILE', registered))
        if persona in ('office', 'engineer', 'doctor', 'teacher') and self.rng.random() < 0.35:
            party.devices.append(self.device('WEB', registered + timedelta(days=self.rng.randint(1, 90))))
        party.home_ip = self.home_ip()
        party.mobile_ip = self.mobile_ip()
        # Tài khoản/ví/thiết bị phải tồn tại trước thời điểm "hiện tại" của bộ sinh.
        for account in party.accounts():
            account.opened_at = min(account.opened_at, self.now - timedelta(hours=1))
        for dev in party.devices:
            dev.registered_at = min(dev.registered_at, self.now - timedelta(hours=1))
        self.parties.append(party)
        return party

    def _link_relationships(self):
        by_province = defaultdict(list)
        for person in self.individuals:
            by_province[person.province_code].append(person)
        for person in self.individuals:
            pool = [p for p in by_province[person.province_code] if p is not person]
            count = self.rng.randint(3, 6)
            chosen = []
            for _ in range(count):
                source = pool if pool and self.rng.random() < 0.6 else self.individuals
                candidate = self.rng.choice(source)
                if candidate is not person and candidate not in chosen:
                    chosen.append(candidate)
            person.contacts = chosen
            if PERSONAS[person.persona][6] or person.persona == 'driver':
                person.employer = self.rng.choice(self.employers)

    def bill_code(self, party: Party, kind: str) -> str:
        key = (party.key, kind)
        if key not in self.bill_codes:
            prefix = {'ELECTRICITY': 'PE', 'WATER': 'NS', 'INTERNET': 'IN', 'MOBILE': 'TB', 'TV': 'TH'}[kind]
            self.bill_codes[key] = f'{prefix}{self.rng.randrange(10**10):010d}'
        return self.bill_codes[key]
