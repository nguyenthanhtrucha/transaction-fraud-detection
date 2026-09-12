"""
Hợp đồng dữ liệu tiếp nhận từ hệ thống nguồn (giao dịch và bằng chứng xác thực).
Đây là "cửa vào" duy nhất của dữ liệu — validate chặt ở đây để mọi giai đoạn
sau (rule engine, scoring) không phải tự vệ lại.

Hệ thống nguồn (core banking, kênh số, cổng thẻ) chỉ biết định danh nghiệp vụ:
số tài khoản và fingerprint thiết bị. hệ thống giám sát giao dịch và phát hiện gian lận tự ánh xạ sang khoá nội bộ (UUID).
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal, Optional

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, IPvAnyAddress, model_validator

TransactionType = Literal[
    "TRANSFER", "QR_PAYMENT", "BILL_PAYMENT", "CARD_PAYMENT",
    "WALLET_TOPUP", "WALLET_WITHDRAW", "CASH_DEPOSIT", "CASH_WITHDRAWAL",
]
Channel = Literal["MOBILE_BANKING", "INTERNET_BANKING", "EWALLET_APP", "ATM", "COUNTER", "POS", "ECOMMERCE"]

CASH_TYPES = {"CASH_DEPOSIT", "CASH_WITHDRAWAL"}
DIGITAL_CHANNELS = {"MOBILE_BANKING", "INTERNET_BANKING", "EWALLET_APP"}
ACCOUNT_NUMBER_PATTERN = r'^\d{10,12}$'  # ví: số điện thoại 10 số; tài khoản/thẻ: 12 số


class DeviceInfo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    fingerprint: str = Field(..., pattern=r'^[0-9a-f]{64}$')
    device_type: Literal["MOBILE", "WEB"]
    os_name: Optional[str] = Field(default=None, max_length=64)


class TransactionIngest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    idempotency_key: str = Field(..., min_length=8, max_length=128)
    occurred_at: AwareDatetime
    amount: Decimal = Field(..., gt=0, max_digits=18, decimal_places=2)
    currency: str = Field(default="VND", pattern=r'^[A-Z]{3}$')
    transaction_type: TransactionType
    channel: Channel
    source_account_number: Optional[str] = Field(default=None, pattern=ACCOUNT_NUMBER_PATTERN)
    destination_account_number: Optional[str] = Field(default=None, pattern=ACCOUNT_NUMBER_PATTERN)
    description: Optional[str] = Field(default=None, max_length=255)
    device: Optional[DeviceInfo] = None
    ip_address: Optional[IPvAnyAddress] = None
    ip_country_code: Optional[str] = Field(default=None, pattern=r'^[A-Z]{2}$')

    @model_validator(mode="after")
    def validate_contract(self) -> "TransactionIngest":
        if self.occurred_at > datetime.now(timezone.utc):
            raise ValueError('occurred_at không được nằm trong tương lai')
        if self.currency == 'VND' and self.amount != self.amount.to_integral_value():
            raise ValueError('Số tiền VND không có phần lẻ')
        if self.ip_country_code and not self.ip_address:
            raise ValueError('ip_country_code cần kèm ip_address từ nguồn tin cậy')
        src, dst = self.source_account_number, self.destination_account_number
        if self.transaction_type == "CASH_DEPOSIT" and (src is not None or dst is None):
            raise ValueError('Nộp tiền mặt chỉ có tài khoản nhận (destination_account_number)')
        if self.transaction_type == "CASH_WITHDRAWAL" and (src is None or dst is not None):
            raise ValueError('Rút tiền mặt chỉ có tài khoản nguồn (source_account_number)')
        if self.transaction_type not in CASH_TYPES and (src is None or dst is None):
            raise ValueError('Giao dịch không dùng tiền mặt cần cả tài khoản nguồn và tài khoản nhận')
        if src is not None and src == dst:
            raise ValueError('Tài khoản nguồn và tài khoản nhận không được trùng nhau')
        if self.transaction_type in CASH_TYPES and self.channel not in {"ATM", "COUNTER"}:
            raise ValueError('Giao dịch tiền mặt chỉ qua ATM hoặc quầy')
        if (self.transaction_type == "CARD_PAYMENT") != (self.channel in {"POS", "ECOMMERCE"}):
            raise ValueError('Thanh toán thẻ đi qua POS hoặc thương mại điện tử và ngược lại')
        if self.device is not None and self.channel not in DIGITAL_CHANNELS:
            raise ValueError('Thông tin thiết bị chỉ áp dụng cho kênh ngân hàng số / ví')
        return self


class TransactionAccepted(BaseModel):
    transaction_id: uuid.UUID
    transaction_ref: str
    status: str
    message: str = "Đã tiếp nhận, đang xử lý"


class AuthEventIngest(BaseModel):
    """Bằng chứng xác thực từ kênh số (OTP sai, đăng nhập lạ) — dữ liệu nguồn, không phải audit."""
    model_config = ConfigDict(extra='forbid')
    event_id: uuid.UUID  # định danh sự kiện do hệ thống nguồn cấp — khoá idempotency
    account_number: str = Field(..., pattern=ACCOUNT_NUMBER_PATTERN)
    occurred_at: AwareDatetime
    event_type: Literal["OTP_FAILED", "LOGIN_UNTRUSTED"]

    @model_validator(mode="after")
    def not_future(self):
        if self.occurred_at > datetime.now(timezone.utc):
            raise ValueError("Thời điểm xác thực không được nằm trong tương lai")
        return self
