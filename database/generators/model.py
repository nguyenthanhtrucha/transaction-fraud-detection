"""Storage-independent records shared by the history loader and the live stream.

Generators talk in business identifiers (account numbers, device fingerprints),
exactly like a core-banking source system would; the history loader maps them
to database keys and the live stream sends them to the ingestion API.
"""
import random
from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from app.core.ids import uuid7


def seeded_uuid7(rng: random.Random, moment: datetime) -> UUID:
    """UUIDv7 reproducible for a given seed: timestamp from the simulated clock, random bits from rng."""
    return uuid7(int(moment.timestamp() * 1000), rng.randbytes(10))


@dataclass
class DeviceSpec:
    fingerprint: str
    device_type: str          # MOBILE | WEB
    os_name: str
    registered_at: datetime   # lần đầu khách hàng dùng thiết bị (trước cửa sổ lịch sử với khách hàng thường)


@dataclass
class AccountSpec:
    account_number: str
    account_type: str         # BANK | EWALLET | CARD
    opened_at: datetime
    status: str = 'ACTIVE'


@dataclass
class Party:
    """Khách hàng như hệ thống nguồn nhìn thấy."""
    key: str                  # khoá nội bộ của generator (ổn định theo seed)
    customer_type: str        # INDIVIDUAL | BUSINESS
    full_name: str
    persona: str              # office, student, merchant, employer, biller, mule...
    occupation: str | None
    province_code: str
    risk_level: str
    onboarded_at: datetime
    income: int = 0
    date_of_birth: date | None = None
    phone_number: str | None = None
    email: str | None = None
    kyc_verified: bool = True
    bank: AccountSpec | None = None
    wallet: AccountSpec | None = None
    card: AccountSpec | None = None
    devices: list[DeviceSpec] = field(default_factory=list)
    home_ip: str | None = None
    mobile_ip: str | None = None
    contacts: list['Party'] = field(default_factory=list)
    employer: 'Party | None' = None
    merchant_kind: str | None = None
    biller_kind: str | None = None
    customer_id: UUID | None = None   # gán khi nạp vào CSDL

    def accounts(self):
        return [a for a in (self.bank, self.wallet, self.card) if a is not None]

    def mobile(self) -> DeviceSpec | None:
        return next((d for d in self.devices if d.device_type == 'MOBILE'), None)

    def web(self) -> DeviceSpec | None:
        return next((d for d in self.devices if d.device_type == 'WEB'), None)


@dataclass
class TxSpec:
    occurred_at: datetime
    transaction_type: str
    channel: str
    amount: int
    source: str | None               # số tài khoản nguồn
    destination: str | None          # số tài khoản nhận
    description: str | None = None
    device: DeviceSpec | None = None
    ip: str | None = None
    ip_country: str | None = None
    label: str | None = None         # mã kịch bản (ground truth, KHÔNG nạp vào CSDL)
    idempotency_key: str = ''
    received_at: datetime | None = None

    def payload(self) -> dict:
        """JSON gửi tới POST /transactions."""
        body = {
            'idempotency_key': self.idempotency_key,
            'occurred_at': self.occurred_at.isoformat(),
            'amount': str(self.amount),
            'currency': 'VND',
            'transaction_type': self.transaction_type,
            'channel': self.channel,
            'source_account_number': self.source,
            'destination_account_number': self.destination,
            'description': self.description,
            'ip_address': self.ip,
            'ip_country_code': self.ip_country,
        }
        if self.device is not None:
            body['device'] = {'fingerprint': self.device.fingerprint, 'device_type': self.device.device_type,
                              'os_name': self.device.os_name}
        return {k: v for k, v in body.items() if v is not None}


@dataclass
class AuthSpec:
    event_id: UUID
    account_number: str
    occurred_at: datetime
    event_type: str                  # OTP_FAILED | LOGIN_UNTRUSTED


@dataclass
class WatchlistSpec:
    entity_type: str
    entity_value: str
    source: str
    reason: str
    effective_from: datetime


@dataclass
class ScenarioResult:
    """Một kịch bản đã dựng: giao dịch, sự kiện xác thực, mục watchlist và nhãn kỳ vọng."""
    code: str                        # vd. S03-TM02-PASS-THROUGH
    title: str
    expected_rules: set[str]         # rule phải khớp ở giao dịch có nhãn; rỗng = không được cảnh báo
    transactions: list[TxSpec] = field(default_factory=list)
    auth_events: list[AuthSpec] = field(default_factory=list)
    watchlist: list[WatchlistSpec] = field(default_factory=list)
    new_parties: list[Party] = field(default_factory=list)
    subject: Party | None = None     # khách hàng bị điều tra (dùng cho seed quy trình demo)
    outcome: str | None = None       # kết quả nghiệp vụ mong muốn cho seed demo (vd. CONFIRMED_FRAUD)
