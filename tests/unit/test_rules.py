"""
Test logic từng rule bằng RiskContext giả lập (không cần CSDL/Context Builder).
Chạy: python -m pytest tests/unit/test_rules.py   (từ gốc repo)
"""
import unittest
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from app.rules.parameters import DEFAULT_PARAMETERS, validate_parameters
from app.rules.context import AccountWindowStats, BaselineStats, RiskContext
from app.rules.frd_rules import (
    FRD01HighVelocity, FRD02NewDevice, FRD03NewIpOrGeo, FRD04AccountTakeover, FRD05SharedDevice,
)
from app.rules.tm_rules import (
    TM01Structuring, TM02PassThrough, TM03FunnelAccount, TM04CircularFlow,
    TM05DeviationFromBaseline, TM06GeographicRisk, TM07NewAccountHighVolume,
)

ACC_A = str(uuid.uuid4())
ACC_B = str(uuid.uuid4())
ACC_C = str(uuid.uuid4())
NOW = datetime(2026, 9, 8, 10, 0, 0, tzinfo=timezone.utc)
MILLION = Decimal("1000000")


def base_context(**overrides) -> RiskContext:
    defaults = dict(
        transaction_id=uuid.uuid4(),
        occurred_at=NOW,
        amount=Decimal("1000000"),
        transaction_type="TRANSFER",
        source_account_id=ACC_A,
        destination_account_id=ACC_B,
        customer_id=uuid.uuid4(),
        customer_risk_level="MEDIUM",
        device_id=uuid.uuid4(),
    )
    defaults.update(overrides)
    return RiskContext(**defaults)


def rule(cls, code, weight, **params):
    return cls(code=code, weight=weight, parameters={**DEFAULT_PARAMETERS[code], **params})


class TestTM01Structuring(unittest.TestCase):
    """Ngưỡng pháp lý: 400 triệu tiền mặt/ngày (QĐ 11/2023/QĐ-TTg), 500 triệu/lệnh chuyển tiền điện tử (TT 27/2025)."""

    def setUp(self):
        self.rule = rule(TM01Structuring, "TM-01", 0.7)

    def test_legal_defaults(self):
        self.assertEqual(DEFAULT_PARAMETERS["TM-01"]["T_cash_amount"], 400_000_000)
        self.assertEqual(DEFAULT_PARAMETERS["TM-01"]["T_eft_amount"], 500_000_000)

    def test_cash_matches_on_enough_near_threshold_days(self):
        ctx = base_context(transaction_type="CASH_DEPOSIT", source_account_id=None, structuring_kind="CASH",
                           amount=390 * MILLION, cash_day_total=390 * MILLION, near_threshold_cash_days=3)
        result = self.rule.evaluate(ctx)
        self.assertTrue(result.matched)
        self.assertEqual(result.matched_signals["structuring_channel"], "CASH")

    def test_cash_needs_minimum_days(self):
        ctx = base_context(structuring_kind="CASH", cash_day_total=390 * MILLION, near_threshold_cash_days=2)
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_cash_day_at_or_above_reporting_level_is_not_structuring(self):
        ctx = base_context(structuring_kind="CASH", cash_day_total=400 * MILLION, near_threshold_cash_days=5)
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_cash_day_below_band_does_not_match(self):
        ctx = base_context(structuring_kind="CASH", cash_day_total=200 * MILLION, near_threshold_cash_days=5)
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_eft_matches_repeated_near_threshold_transfers(self):
        ctx = base_context(structuring_kind="EFT", amount=480 * MILLION, near_threshold_eft_count=3)
        result = self.rule.evaluate(ctx)
        self.assertTrue(result.matched)
        self.assertEqual(result.matched_signals["near_threshold_count"], 3)

    def test_eft_amount_outside_band(self):
        for amount in (300 * MILLION, 500 * MILLION):
            ctx = base_context(structuring_kind="EFT", amount=amount, near_threshold_eft_count=5)
            self.assertFalse(self.rule.evaluate(ctx).matched, amount)

    def test_eft_needs_minimum_count(self):
        ctx = base_context(structuring_kind="EFT", amount=480 * MILLION, near_threshold_eft_count=2)
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_other_types_not_applicable(self):
        self.assertFalse(self.rule.evaluate(base_context(structuring_kind=None)).matched)


class TestTM02PassThrough(unittest.TestCase):
    def setUp(self):
        self.rule = rule(TM02PassThrough, "TM-02", 0.65)

    def test_matches_when_almost_all_money_passed_through(self):
        ctx = base_context(
            amount=Decimal("47000000"),
            inbound_window=AccountWindowStats(count=1, total_amount=Decimal("48500000")),
        )
        self.assertTrue(self.rule.evaluate(ctx).matched)

    def test_small_amounts_are_below_materiality(self):
        # Bạn gửi 200 nghìn chia tiền ăn, khách hàng chuyển lại 190 nghìn — không phải chuyển tiếp.
        ctx = base_context(
            amount=Decimal("190000"),
            inbound_window=AccountWindowStats(count=1, total_amount=Decimal("200000")),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_payment_for_goods_is_not_pass_through(self):
        ctx = base_context(
            transaction_type="QR_PAYMENT", amount=Decimal("47000000"),
            inbound_window=AccountWindowStats(count=1, total_amount=Decimal("48500000")),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_no_match_when_money_stays_in_account(self):
        ctx = base_context(
            amount=Decimal("1000000"),
            inbound_window=AccountWindowStats(count=1, total_amount=Decimal("10000000")),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_outflow_far_above_inflow_is_own_funds_not_pass_through(self):
        # Doanh nghiệp nhận 25 triệu rồi trả 60 triệu tiền hàng từ số dư sẵn có.
        ctx = base_context(
            amount=Decimal("60000000"),
            inbound_window=AccountWindowStats(count=1, total_amount=Decimal("25000000")),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_no_evidence_without_inbound_money(self):
        ctx = base_context(inbound_window=AccountWindowStats(count=0, total_amount=Decimal("0")))
        self.assertTrue(self.rule.evaluate(ctx).insufficient_data)


class TestTM03FunnelAccount(unittest.TestCase):
    def setUp(self):
        self.rule = rule(TM03FunnelAccount, "TM-03", 0.65)

    def test_matches_with_enough_senders_and_exit_ratio(self):
        ctx = base_context(
            amount=Decimal("80000000"), destination_account_id=ACC_C,
            inbound_window=AccountWindowStats(count=5, total_amount=Decimal("100000000"), distinct_counterparties=5),
        )
        self.assertTrue(self.rule.evaluate(ctx).matched)

    def test_no_match_with_too_few_senders(self):
        ctx = base_context(
            inbound_window=AccountWindowStats(count=2, total_amount=Decimal("10000000"), distinct_counterparties=2),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_no_match_when_outflow_is_many_times_the_inflow(self):
        ctx = base_context(
            amount=Decimal("90000000"),
            inbound_window=AccountWindowStats(count=6, total_amount=Decimal("30000000"), distinct_counterparties=6),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_small_collections_are_below_materiality(self):
        ctx = base_context(
            amount=Decimal("900000"),
            inbound_window=AccountWindowStats(count=6, total_amount=Decimal("1000000"), distinct_counterparties=6),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)


class TestTM04CircularFlow(unittest.TestCase):
    def setUp(self):
        self.rule = rule(TM04CircularFlow, "TM-04", 0.75)

    def closing(self, edges, amount=242 * MILLION):
        # Giao dịch hiện tại C -> A khép vòng A -> B -> C (lịch sử).
        return base_context(source_account_id=ACC_C, destination_account_id=ACC_A, amount=amount,
                            local_graph_edges=edges)

    def test_matches_value_preserving_cycle(self):
        result = self.rule.evaluate(self.closing([(ACC_A, ACC_B, 250 * MILLION), (ACC_B, ACC_C, 246 * MILLION)]))
        self.assertTrue(result.matched)
        self.assertGreater(result.matched_signals["value_ratio"], 0.9)

    def test_independent_payments_forming_a_loop_do_not_match(self):
        # Khách trả tiền hàng 250 triệu, nhà cung cấp trả lương 15 triệu cho người khác... tình cờ khép vòng.
        edges = [(ACC_A, ACC_B, 250 * MILLION), (ACC_B, ACC_C, 15 * MILLION)]
        self.assertFalse(self.rule.evaluate(self.closing(edges)).matched)

    def test_small_or_non_transfer_transactions_are_not_evaluated(self):
        edges = [(ACC_A, ACC_B, MILLION), (ACC_B, ACC_C, MILLION)]
        self.assertFalse(self.rule.evaluate(self.closing(edges, amount=MILLION)).matched)
        ctx = self.closing([(ACC_A, ACC_B, 250 * MILLION), (ACC_B, ACC_C, 246 * MILLION)])
        ctx.transaction_type = "QR_PAYMENT"
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_no_match_without_cycle(self):
        ctx = base_context(source_account_id=ACC_A, destination_account_id=ACC_B, amount=100 * MILLION,
                           local_graph_edges=[(ACC_B, ACC_C, 100 * MILLION)])
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_no_match_when_cycle_exceeds_max_depth(self):
        amount = 100 * MILLION
        long_chain = [(ACC_A, "n1", amount), ("n1", "n2", amount), ("n2", "n3", amount),
                      ("n3", "n4", amount), ("n4", ACC_A, amount)]
        short = rule(TM04CircularFlow, "TM-04", 0.75, N_max_depth=2)
        ctx = base_context(source_account_id=ACC_A, destination_account_id="n1", amount=amount,
                           local_graph_edges=long_chain)
        self.assertFalse(short.evaluate(ctx).matched)


class TestTM05Deviation(unittest.TestCase):
    def setUp(self):
        self.rule = rule(TM05DeviationFromBaseline, "TM-05", 0.55)

    def test_no_evidence_when_history_too_short(self):
        ctx = base_context(baseline=BaselineStats(mean_amount=Decimal("1000000"), stddev_amount=Decimal("200000"), sample_size=3))
        self.assertTrue(self.rule.evaluate(ctx).insufficient_data)

    def test_matches_with_large_deviation_and_extra_signals(self):
        ctx = base_context(
            amount=Decimal("50000000"),
            baseline=BaselineStats(mean_amount=Decimal("1000000"), stddev_amount=Decimal("200000"), sample_size=20),
            device_is_new=True, ip_is_new=True,
        )
        self.assertTrue(self.rule.evaluate(ctx).matched)

    def test_no_match_with_large_deviation_but_no_extra_signals(self):
        ctx = base_context(
            amount=Decimal("50000000"),
            baseline=BaselineStats(mean_amount=Decimal("1000000"), stddev_amount=Decimal("200000"), sample_size=20),
            device_is_new=False, ip_is_new=False, occurred_at=NOW.replace(hour=10),
        )
        self.assertFalse(self.rule.evaluate(ctx).matched)


class TestTM06GeographicRisk(unittest.TestCase):
    def setUp(self):
        self.rule = rule(TM06GeographicRisk, "TM-06", 0.60)

    def test_no_match_without_watchlist_hit(self):
        ctx = base_context(is_watchlisted_country=False, is_watchlisted_destination=False)
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_matches_with_watchlist_and_extra_signal(self):
        result = self.rule.evaluate(base_context(is_watchlisted_destination=True, device_is_new=True))
        self.assertTrue(result.matched)
        self.assertTrue(result.watchlist_hit)

    def test_watchlisted_device_is_a_watchlist_subject(self):
        result = self.rule.evaluate(base_context(is_watchlisted_device=True, ip_is_new=True))
        self.assertTrue(result.matched)
        self.assertTrue(result.watchlist_hit)
        self.assertTrue(result.matched_signals["watchlisted_device"])

    def test_watchlisted_device_still_needs_an_extra_signal(self):
        self.assertFalse(self.rule.evaluate(base_context(is_watchlisted_device=True)).matched)


class TestTM07NewAccountHighVolume(unittest.TestCase):
    def setUp(self):
        self.rule = rule(TM07NewAccountHighVolume, "TM-07", 0.60)

    def activity(self, count, total, age=5):
        return [{"account_id": ACC_A, "account_number": "100790001234", "age_days": age,
                 "count": count, "total": Decimal(total)}]

    def test_matches_new_account_with_volume_and_count(self):
        result = self.rule.evaluate(base_context(new_account_activity=self.activity(14, 150_000_000)))
        self.assertTrue(result.matched)
        self.assertEqual(result.matched_signals["window_count"], 14)

    def test_needs_both_count_and_volume(self):
        self.assertFalse(self.rule.evaluate(base_context(new_account_activity=self.activity(4, 150_000_000))).matched)
        self.assertFalse(self.rule.evaluate(base_context(new_account_activity=self.activity(20, 30_000_000))).matched)

    def test_no_new_account(self):
        self.assertFalse(self.rule.evaluate(base_context(new_account_activity=[])).matched)


class TestFRD01Velocity(unittest.TestCase):
    def setUp(self):
        self.rule = rule(FRD01HighVelocity, "FRD-01", 0.70)

    def test_matches_over_threshold(self):
        self.assertTrue(self.rule.evaluate(base_context(velocity_by_account=AccountWindowStats(count=7))).matched)

    def test_no_match_under_threshold(self):
        self.assertFalse(self.rule.evaluate(base_context(velocity_by_account=AccountWindowStats(count=3))).matched)


class TestFRD02NewDevice(unittest.TestCase):
    def setUp(self):
        self.rule = rule(FRD02NewDevice, "FRD-02", 0.50)

    def test_no_match_when_device_not_new(self):
        self.assertFalse(self.rule.evaluate(base_context(device_is_new=False)).matched)

    def test_no_match_new_device_alone_without_extra_signals(self):
        """Đúng triết lý: thiết bị mới một mình KHÔNG được tự thành alert."""
        ctx = base_context(device_is_new=True, ip_is_new=False, auth_signal_score=0.0, auth_failed_otp_count=0)
        self.assertFalse(self.rule.evaluate(ctx).matched)

    def test_matches_new_device_with_enough_extra_signals(self):
        ctx = base_context(device_is_new=True, ip_is_new=True, auth_failed_otp_count=2, auth_signal_triggered=True)
        self.assertTrue(self.rule.evaluate(ctx).matched)


class TestFRD03NewIpOrGeo(unittest.TestCase):
    def setUp(self):
        self.rule = rule(FRD03NewIpOrGeo, "FRD-03", 0.55)

    def test_no_match_when_ip_not_new(self):
        self.assertFalse(self.rule.evaluate(base_context(ip_is_new=False)).matched)

    def test_matches_new_ip_with_watchlist_signal(self):
        self.assertTrue(self.rule.evaluate(base_context(ip_is_new=True, is_watchlisted_ip=True)).matched)

    def test_no_match_new_ip_alone(self):
        ctx = base_context(ip_is_new=True, is_watchlisted_ip=False, is_watchlisted_country=False, device_is_new=False)
        self.assertFalse(self.rule.evaluate(ctx).matched)


class TestFRD04AccountTakeover(unittest.TestCase):
    def setUp(self):
        self.rule = rule(FRD04AccountTakeover, "FRD-04", 0.80)

    def test_matches_with_multiple_ato_signals(self):
        ctx = base_context(
            amount=Decimal("100000000"),
            device_is_new=True, ip_is_new=True, auth_failed_otp_count=3,
            baseline=BaselineStats(mean_amount=Decimal("1000000"), stddev_amount=Decimal("100000"), sample_size=15),
        )
        self.assertTrue(self.rule.evaluate(ctx).matched)

    def test_no_match_with_only_two_signals(self):
        ctx = base_context(device_is_new=True, ip_is_new=True, auth_failed_otp_count=0)
        self.assertFalse(self.rule.evaluate(ctx).matched)


class TestFRD05SharedDevice(unittest.TestCase):
    """TT 25/2025/TT-NHNN: một thiết bị giao dịch cho nhiều hơn một tài khoản."""

    def setUp(self):
        self.rule = rule(FRD05SharedDevice, "FRD-05", 0.50)

    def test_matches_when_device_used_by_two_customers(self):
        result = self.rule.evaluate(base_context(device_customer_count=2))
        self.assertTrue(result.matched)
        self.assertEqual(result.matched_signals["device_customer_count"], 2)

    def test_single_customer_device(self):
        self.assertFalse(self.rule.evaluate(base_context(device_customer_count=1)).matched)

    def test_no_device(self):
        self.assertFalse(self.rule.evaluate(base_context(device_id=None, device_customer_count=0)).matched)


class TestParameterValidation(unittest.TestCase):
    def test_defaults_are_valid(self):
        for code, params in DEFAULT_PARAMETERS.items():
            with self.subTest(code=code):
                validate_parameters(code, params)

    def test_cross_parameter_checks(self):
        with self.assertRaises(ValueError):
            validate_parameters("TM-01", {**DEFAULT_PARAMETERS["TM-01"], "N_days": 9, "W_days": 7})
        with self.assertRaises(ValueError):
            validate_parameters("TM-02", {**DEFAULT_PARAMETERS["TM-02"], "R_max_ratio": 0.5})
        with self.assertRaises(ValueError):
            validate_parameters("FRD-05", {**DEFAULT_PARAMETERS["FRD-05"], "N_customers": 1})
        with self.assertRaises(ValueError):
            validate_parameters("TM-01", {**DEFAULT_PARAMETERS["TM-01"], "R_near_ratio": 1.5})


if __name__ == "__main__":
    unittest.main()
