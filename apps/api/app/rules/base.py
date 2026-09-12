"""
BaseRule — lớp trừu tượng cho mọi rule (mẫu Strategy).
Thêm một rule mới CHỈ cần: tạo lớp kế thừa BaseRule + đăng ký vào registry.py,
KHÔNG được sửa rule_engine.py.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.rules.context import RiskContext


@dataclass
class RuleResult:
    rule_code: str
    matched: bool
    rule_version: int | None = None
    contribution: float = 0.0          # đóng góp vào công thức noisy-OR, 0..weight
    matched_signals: dict[str, Any] = field(default_factory=dict)
    reason: str = ""                    # lý do dễ đọc, dùng cho endpoint /explanation
    insufficient_data: bool = False     # True nếu thiếu dữ liệu -> KHÔNG suy đoán, coi như không khớp
    watchlist_hit: bool = False         # True nếu rule khớp nhờ một mục watchlist -> dùng hệ số nhóm WL


class BaseRule(ABC):
    code: str            # ví dụ "TM-01"
    weight: float         # trọng số w_i trong công thức noisy-OR

    def __init__(self, code: str, weight: float, parameters: dict):
        self.code = code
        self.weight = weight
        self.parameters = parameters

    @abstractmethod
    def evaluate(self, context: RiskContext) -> RuleResult:
        """
        Đánh giá rule trên một RiskContext đã được Context Builder chuẩn bị sẵn.
        Rule KHÔNG được tự truy vấn CSDL — mọi dữ liệu đã có trong context.
        """
        raise NotImplementedError

    def _no_evidence(self, reason: str = "Không đủ bằng chứng") -> RuleResult:
        """Rule gọi hàm này khi context thiếu dữ liệu cần thiết — không suy đoán."""
        return RuleResult(rule_code=self.code, matched=False, insufficient_data=True, reason=reason)
