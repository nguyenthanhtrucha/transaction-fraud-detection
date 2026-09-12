"""
Risk scoring — công thức noisy-OR (mục 2.7 roadmap):

    score = 100 * min(1, multiplier * (1 - PRODUCT_i(1 - contribution_i)))

Lý do dùng nhân xác suất bù thay vì cộng trọng số: cộng dễ vượt 1 khi nhiều
rule cùng khớp và làm điểm nhảy vọt phi tuyến; công thức nhân luôn nằm trong
[0,1], tăng đơn điệu theo số rule khớp, và diễn giải được như "xác suất ít
nhất một tín hiệu là thật".

QUAN TRỌNG: dùng Decimal, không dùng float — để làm tròn khớp với ràng buộc
NUMERIC/CHECK trong schema.sql (xem Lỗi thường gặp GĐ7).
"""
from decimal import Decimal, ROUND_HALF_UP

from app.rules.base import RuleResult

CUSTOMER_RISK_MULTIPLIER = {
    "LOW": Decimal("1.00"),
    "MEDIUM": Decimal("1.15"),
    "HIGH": Decimal("1.35"),
}

# Ranh giới mặc định; giá trị thật do Admin chỉnh ở system_config.risk_levels.
DEFAULT_RISK_LEVELS = {"medium": 25, "high": 50, "critical": 80}


def apply_group_weights(rule_results: list[RuleResult], rule_groups: dict, group_weights: dict | None) -> None:
    """
    Nhân đóng góp của mỗi rule khớp với hệ số nhóm (system_config.group_weights):
    TM / FRD theo nhóm của rule, WL khi rule khớp nhờ một mục watchlist.
    Đóng góp sau khi nhân bị chặn ở 1 để noisy-OR vẫn nằm trong [0, 1].
    Ghi lại trọng số gốc và hệ số vào matched_signals["scoring"] để giải thích điểm.
    """
    if not group_weights:
        return
    for r in rule_results:
        if not r.matched:
            continue
        group = "WL" if r.watchlist_hit else (rule_groups.get(r.rule_code) or r.rule_code.split("-")[0])
        factor = Decimal(str(group_weights.get(group, 1)))
        base = Decimal(str(r.contribution))
        r.contribution = float(min(Decimal("1"), base * factor))
        r.matched_signals = {**r.matched_signals,
                             "scoring": {"rule_weight": float(base), "group": group, "group_weight": float(factor)}}


def compute_risk_score(rule_results: list[RuleResult], customer_risk_level: str) -> tuple[Decimal, dict]:
    """
    Trả về (risk_score 0..100 dạng Decimal làm tròn 2 chữ số, breakdown để giải thích).
    """
    matched = [r for r in rule_results if r.matched]

    product_term = Decimal("1")
    breakdown = []
    for r in matched:
        contribution = Decimal(str(r.contribution))
        product_term *= (Decimal("1") - contribution)
        breakdown.append({"rule_code": r.rule_code, "contribution": float(contribution), "reason": r.reason})

    base_probability = Decimal("1") - product_term  # nằm trong [0, 1)

    multiplier = CUSTOMER_RISK_MULTIPLIER.get(customer_risk_level, Decimal("1.00"))
    capped = min(Decimal("1"), multiplier * base_probability)

    score = (capped * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return score, {
        "base_probability": float(base_probability),
        "customer_risk_multiplier": float(multiplier),
        "matched_rules": breakdown,
    }


def to_risk_level(score: Decimal, levels: dict | None = None) -> str:
    """
    Ánh xạ điểm -> mức theo ranh giới `levels` ({medium, high, critical}, cận dưới
    tính vào mức trên: 25.00 là MEDIUM). Mặc định 25/50/80. Mức được lưu cùng giao
    dịch lúc chấm điểm; đổi ranh giới không tính lại giao dịch cũ (baseline 0001).
    """
    bounds = levels or DEFAULT_RISK_LEVELS
    if score >= Decimal(str(bounds["critical"])):
        return "CRITICAL"
    if score >= Decimal(str(bounds["high"])):
        return "HIGH"
    if score >= Decimal(str(bounds["medium"])):
        return "MEDIUM"
    return "LOW"
