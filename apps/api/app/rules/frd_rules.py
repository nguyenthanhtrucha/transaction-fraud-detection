"""
Rule nhóm Fraud Detection. Cả 4 rule (FRD-01..FRD-04) đều được implement đầy đủ.
"""
from app.rules.base import BaseRule, RuleResult
from app.rules.context import RiskContext


class FRD01HighVelocity(BaseRule):
    """Tần suất giao dịch bất thường theo account/device trong cửa sổ ngắn."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        min_count = int(self.parameters["N_count"])
        by_account = context.velocity_by_account.count
        by_device = context.velocity_by_device.count
        peak = max(by_account, by_device)

        if peak < min_count:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"{peak}/{min_count} giao dịch trong cửa sổ {self.parameters['W_minutes']} phút")

        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"count_by_account": by_account, "count_by_device": by_device},
            reason=f"{peak} giao dịch trong {self.parameters['W_minutes']} phút, vượt ngưỡng {min_count}",
        )


class FRD02NewDevice(BaseRule):
    """Thiết bị lạ — CHỈ khớp khi có thêm >= K tín hiệu bổ sung (không đứng một mình)."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if not context.device_is_new:
            return RuleResult(rule_code=self.code, matched=False, reason="Thiết bị đã được biết đến trước đây")

        k_min_signals = int(self.parameters["K_min_signals"])
        extra_signals = []
        if context.ip_is_new:
            extra_signals.append("new_ip")
        if context.auth_signal_triggered:
            extra_signals.append("auth_signal")  # OTP evidence counts only once

        matched = len(extra_signals) >= k_min_signals
        if not matched:
            return RuleResult(
                rule_code=self.code, matched=False,
                reason=f"Thiết bị mới nhưng chỉ {len(extra_signals)}/{k_min_signals} tín hiệu bổ sung — không đủ để khớp",
            )

        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"extra_signals": extra_signals, "auth_signal_score": context.auth_signal_score},
            reason=f"Thiết bị mới kèm {extra_signals}",
        )


class FRD03NewIpOrGeo(BaseRule):
    """IP/quốc gia lạ — cần thêm tín hiệu bổ sung (proxy/VPN, watchlist) mới khớp,
    một mình 'IP mới' không đủ (tương tự triết lý của FRD-02)."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if not context.ip_is_new:
            return RuleResult(rule_code=self.code, matched=False, reason="IP đã từng được dùng trước đây")

        k_min_signals = int(self.parameters["K_min_signals"])
        extra_signals = []
        if context.is_watchlisted_ip:
            extra_signals.append("watchlisted_ip")
        if context.is_watchlisted_country:
            extra_signals.append("watchlisted_country")
        if context.device_is_new:
            extra_signals.append("new_device")

        matched = len(extra_signals) >= k_min_signals
        if not matched:
            return RuleResult(
                rule_code=self.code, matched=False,
                reason=f"IP mới nhưng chỉ {len(extra_signals)}/{k_min_signals} tín hiệu bổ sung",
            )

        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"extra_signals": extra_signals},
            reason=f"IP mới kèm {extra_signals}",
            watchlist_hit=any(s.startswith("watchlisted_") for s in extra_signals),
        )


class FRD04AccountTakeover(BaseRule):
    """Composite ATO — đếm số dấu hiệu chiếm đoạt tài khoản trong cửa sổ ngắn."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        k_min_signals = int(self.parameters["K_min_signals"])
        signals = []
        if context.device_is_new:
            signals.append("new_device")
        if context.ip_is_new:
            signals.append("new_ip")
        if context.auth_signal_triggered:
            signals.append("auth_signal")
        from decimal import Decimal
        if context.baseline.has_enough_history and context.amount > context.baseline.mean_amount * Decimal(str(self.parameters['R_amount_multiplier'])):
            signals.append("abnormally_high_amount")

        matched = len(signals) >= k_min_signals
        if not matched:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Chỉ {len(signals)}/{k_min_signals} dấu hiệu ATO")

        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"ato_signals": signals},
            reason=f"Phát hiện {len(signals)} dấu hiệu ATO: {signals}",
        )


class FRD05SharedDevice(BaseRule):
    """Một thiết bị thực hiện giao dịch cho nhiều khách hàng khác nhau (dấu hiệu tài khoản
    bị thuê/mua bán hoặc do một nhóm điều khiển)."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if context.device_id is None:
            return RuleResult(rule_code=self.code, matched=False, reason="Giao dịch không có thiết bị")
        need = int(self.parameters["N_customers"])
        count = context.device_customer_count
        if count < need:
            return RuleResult(rule_code=self.code, matched=False,
                              reason=f"Thiết bị dùng cho {count}/{need} khách hàng trong {self.parameters['W_days']} ngày")
        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"device_customer_count": count, "window_days": self.parameters["W_days"]},
            reason=f"Thiết bị đã giao dịch cho {count} khách hàng khác nhau trong {self.parameters['W_days']} ngày",
        )
