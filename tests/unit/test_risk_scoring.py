"""
Test công thức noisy-OR (Task 7.1) và mapping risk_level (Task 7.2).
Chạy: python -m pytest tests/unit/test_risk_scoring.py   (từ gốc repo)
Chỉ dùng stdlib + app.rules.base + app.monitoring.risk_scoring — không cần
cài SQLAlchemy/FastAPI để chạy bộ test này.
"""
import unittest
from decimal import Decimal

from app.rules.base import RuleResult
from app.monitoring.risk_scoring import apply_group_weights, compute_risk_score, to_risk_level


def _match(rule_code: str, contribution: float) -> RuleResult:
    return RuleResult(rule_code=rule_code, matched=True, contribution=contribution)


def _no_match(rule_code: str) -> RuleResult:
    return RuleResult(rule_code=rule_code, matched=False)


class TestNoisyOrScoring(unittest.TestCase):
    def test_no_rule_matched_gives_zero(self):
        score, _ = compute_risk_score([_no_match("TM-01"), _no_match("FRD-01")], "LOW")
        self.assertEqual(score, Decimal("0.00"))

    def test_single_rule_matched_equals_its_weight(self):
        # Không có tín hiệu khác + khách hàng LOW risk (multiplier 1.00)
        # => score phải bằng đúng contribution * 100
        score, _ = compute_risk_score([_match("TM-01", 0.70)], "LOW")
        self.assertEqual(score, Decimal("70.00"))

    def test_two_rules_never_simply_add(self):
        # 0.70 + 0.65 = 1.35 -> SAI nếu cộng thẳng vì vượt 100.
        # noisy-OR: 1 - (1-0.70)(1-0.65) = 1 - 0.30*0.35 = 1 - 0.105 = 0.895 -> 89.50
        score, _ = compute_risk_score([_match("TM-01", 0.70), _match("TM-02", 0.65)], "LOW")
        self.assertEqual(score, Decimal("89.50"))
        self.assertLess(score, Decimal("100.00"), "Điểm không được vượt 100")

    def test_score_is_monotonic_with_more_matched_rules(self):
        one = compute_risk_score([_match("TM-01", 0.50)], "LOW")[0]
        two = compute_risk_score([_match("TM-01", 0.50), _match("FRD-01", 0.30)], "LOW")[0]
        three = compute_risk_score(
            [_match("TM-01", 0.50), _match("FRD-01", 0.30), _match("FRD-04", 0.80)], "LOW"
        )[0]
        self.assertLess(one, two)
        self.assertLess(two, three)

    def test_score_never_exceeds_100_even_with_many_high_weight_rules(self):
        results = [_match(f"R-{i}", 0.90) for i in range(6)]
        score, _ = compute_risk_score(results, "HIGH")  # multiplier 1.35 làm điểm dễ vượt 1
        self.assertLessEqual(score, Decimal("100.00"))

    def test_customer_risk_multiplier_increases_score(self):
        low = compute_risk_score([_match("TM-01", 0.40)], "LOW")[0]
        medium = compute_risk_score([_match("TM-01", 0.40)], "MEDIUM")[0]
        high = compute_risk_score([_match("TM-01", 0.40)], "HIGH")[0]
        self.assertEqual((low, medium, high), (Decimal("40.00"), Decimal("46.00"), Decimal("54.00")))
        self.assertLess(low, medium)
        self.assertLess(medium, high)

    def test_unmatched_rules_do_not_contribute(self):
        with_extra_unmatched = compute_risk_score(
            [_match("TM-01", 0.50), _no_match("FRD-01")], "LOW"
        )[0]
        without_extra = compute_risk_score([_match("TM-01", 0.50)], "LOW")[0]
        self.assertEqual(with_extra_unmatched, without_extra)


class TestGroupWeights(unittest.TestCase):
    """system_config.group_weights nhân vào đóng góp của rule khớp (TM / FRD / WL)."""

    WEIGHTS = {"TM": 1.0, "FRD": 0.8, "WL": 1.4}
    GROUPS = {"TM-01": "TM", "FRD-01": "FRD", "TM-06": "TM", "FRD-03": "FRD"}

    def test_group_factor_scales_contribution(self):
        results = [_match("FRD-01", 0.50)]
        apply_group_weights(results, self.GROUPS, self.WEIGHTS)
        self.assertAlmostEqual(results[0].contribution, 0.40)
        self.assertEqual(results[0].matched_signals["scoring"],
                         {"rule_weight": 0.5, "group": "FRD", "group_weight": 0.8})
        self.assertEqual(compute_risk_score(results, "LOW")[0], Decimal("40.00"))

    def test_watchlist_hit_uses_wl_factor_and_caps_at_one(self):
        hit = RuleResult(rule_code="TM-06", matched=True, contribution=0.80, watchlist_hit=True)
        apply_group_weights([hit], self.GROUPS, self.WEIGHTS)
        self.assertEqual(hit.matched_signals["scoring"]["group"], "WL")
        self.assertEqual(hit.contribution, 1.0)  # 0.80 × 1.4 bị chặn ở 1

    def test_neutral_factor_keeps_exact_contribution(self):
        # Hệ số 1 không được làm tròn đóng góp (giữ biên 24.99 / 25 của ngưỡng cảnh báo).
        results = [_match("TM-01", 0.2499)]
        apply_group_weights(results, self.GROUPS, self.WEIGHTS)
        self.assertEqual(compute_risk_score(results, "LOW")[0], Decimal("24.99"))

    def test_unmatched_rules_untouched(self):
        miss = _no_match("FRD-01")
        apply_group_weights([miss], self.GROUPS, self.WEIGHTS)
        self.assertEqual((miss.contribution, miss.matched_signals), (0.0, {}))


class TestRiskLevelMapping(unittest.TestCase):
    """Ranh giới mặc định 25/50/80 và ranh giới do Admin cấu hình."""

    def test_configured_bands(self):
        levels = {"medium": 20, "high": 30, "critical": 60}
        cases = [("19.99", "LOW"), ("20.00", "MEDIUM"), ("29.99", "MEDIUM"),
                 ("30.00", "HIGH"), ("59.99", "HIGH"), ("60.00", "CRITICAL")]
        for score, expected_level in cases:
            with self.subTest(score=score):
                self.assertEqual(to_risk_level(Decimal(score), levels), expected_level)

    def test_boundaries_match_schema_constraint(self):
        cases = [
            (Decimal("0.00"), "LOW"),
            (Decimal("24.99"), "LOW"),
            (Decimal("25.00"), "MEDIUM"),
            (Decimal("49.99"), "MEDIUM"),
            (Decimal("50.00"), "HIGH"),
            (Decimal("79.99"), "HIGH"),
            (Decimal("80.00"), "CRITICAL"),
            (Decimal("100.00"), "CRITICAL"),
        ]
        for score, expected_level in cases:
            with self.subTest(score=score):
                self.assertEqual(to_risk_level(score), expected_level)


if __name__ == "__main__":
    unittest.main()
