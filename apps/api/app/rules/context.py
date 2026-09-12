"""
RiskContext — gói toàn bộ dữ liệu mà các rule có thể cần, được Context Builder
truy vấn MỘT LẦN rồi chia sẻ cho mọi rule (Task 6.2). Rule không tự query CSDL.
"""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID


@dataclass
class AccountWindowStats:
    """Thống kê giao dịch của một tài khoản trong một cửa sổ thời gian."""
    count: int = 0
    total_amount: Decimal = Decimal("0")
    distinct_counterparties: int = 0


@dataclass
class BaselineStats:
    """Baseline hành vi lịch sử của khách hàng (dùng cho TM-05)."""
    mean_amount: Decimal = Decimal("0")
    stddev_amount: Decimal = Decimal("0")
    sample_size: int = 0
    minimum_sample_size: int = 10

    @property
    def has_enough_history(self) -> bool:
        # Cần tối thiểu một số mẫu để baseline có ý nghĩa thống kê
        return self.sample_size >= self.minimum_sample_size


@dataclass
class RiskContext:
    transaction_id: UUID
    occurred_at: datetime
    amount: Decimal
    transaction_type: str

    source_account_id: Optional[UUID]
    destination_account_id: Optional[UUID]
    customer_id: Optional[UUID]
    customer_risk_level: str  # LOW/MEDIUM/HIGH — dùng cho hệ số nhân

    device_id: Optional[UUID]
    channel: Optional[str] = None
    device_is_new: bool = False          # thiết bị lần đầu gắn với khách hàng trong N phút gần đây
    ip_address: Optional[str] = None
    ip_is_new: bool = False
    ip_country_code: Optional[str] = None

    # Thống kê cửa sổ ngắn (FRD-01 velocity)
    velocity_by_account: AccountWindowStats = field(default_factory=AccountWindowStats)
    velocity_by_device: AccountWindowStats = field(default_factory=AccountWindowStats)

    # Thống kê cửa sổ dài hơn (TM-02 pass-through, TM-03 funnel)
    inbound_window: AccountWindowStats = field(default_factory=AccountWindowStats)
    outbound_window: AccountWindowStats = field(default_factory=AccountWindowStats)

    # TM-01 structuring quanh ngưỡng báo cáo: 'CASH' (tiền mặt, cộng dồn theo ngày của
    # khách hàng) hoặc 'EFT' (lệnh chuyển tiền điện tử); None = loại giao dịch không áp dụng.
    structuring_kind: Optional[str] = None
    cash_day_total: Decimal = Decimal("0")       # tổng mọi giao dịch tiền mặt trong ngày, gồm giao dịch hiện tại
    near_threshold_cash_days: int = 0             # số ngày có tổng tiền mặt nằm trong dải sát ngưỡng
    near_threshold_eft_count: int = 0             # số lệnh chuyển tiền sát ngưỡng, gồm giao dịch hiện tại

    # TM-07: hoạt động của tài khoản mới mở tham gia giao dịch
    # [{account_id, account_number, age_days, count, total}]
    new_account_activity: list[dict] = field(default_factory=list)

    # FRD-05: số khách hàng khác nhau đã giao dịch từ cùng thiết bị trong cửa sổ, gồm khách hàng hiện tại
    device_customer_count: int = 0

    baseline: BaselineStats = field(default_factory=BaselineStats)

    is_watchlisted_destination: bool = False
    is_watchlisted_country: bool = False
    is_watchlisted_ip: bool = False
    is_watchlisted_device: bool = False

    # Tín hiệu xác thực bổ trợ (AUTH-SIG-01) — KHÔNG bao giờ tự thành alert
    auth_signal_score: float = 0.0       # 0..1, càng cao càng đáng ngờ về xác thực
    auth_failed_otp_count: int = 0
    auth_signal_triggered: bool = False
    auth_event_ids: list[str] = field(default_factory=list)
    graph_truncated: bool = False
    rule_contexts: dict = field(default_factory=dict, repr=False)
    rule_snapshots: dict = field(default_factory=dict, repr=False)

    # Đồ thị giao dịch cục bộ quanh tài khoản (cạnh có hướng src->dst), dùng cho TM-04.
    # Context Builder giới hạn số cạnh và độ sâu BFS để tránh treo hệ thống.
    local_graph_edges: list[tuple[str, str]] = field(default_factory=list)

    # Nghĩa vụ báo cáo pháp lý của giao dịch (app.core.regulatory) — không phải dấu hiệu rủi ro.
    regulatory_flags: list[str] = field(default_factory=list)

    # Có đủ dữ liệu lịch sử để đánh giá rule hành vi hay không
    has_sufficient_history: bool = True
