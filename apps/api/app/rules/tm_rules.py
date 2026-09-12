"""
Rule nhóm Transaction Monitoring (AML-oriented): TM-01..TM-07.
"""
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.rules.base import BaseRule, RuleResult
from app.rules.context import RiskContext

# Lệnh đưa tiền ra khỏi tài khoản (không phải thanh toán hàng hoá/dịch vụ).
OUTFLOW_TYPES = frozenset({"TRANSFER", "CASH_WITHDRAWAL"})


class TM01Structuring(BaseRule):
    """Chia nhỏ giao dịch quanh ngưỡng báo cáo (structuring).

    - Tiền mặt: mức báo cáo giao dịch giá trị lớn được cộng dồn theo ngày, nên việc
      né báo cáo thể hiện ở nhiều NGÀY có tổng tiền mặt nằm sát dưới mức đó.
    - Chuyển tiền điện tử: mức báo cáo tính theo từng giao dịch, nên việc né báo cáo
      thể hiện ở nhiều LỆNH sát dưới mức đó trong thời gian ngắn.
    """

    def evaluate(self, context: RiskContext) -> RuleResult:
        p = self.parameters
        ratio = Decimal(str(p["R_near_ratio"]))

        if context.structuring_kind == "CASH":
            threshold = Decimal(str(p["T_cash_amount"]))
            floor = threshold * ratio
            days, need = context.near_threshold_cash_days, int(p["N_days"])
            if not floor <= context.cash_day_total < threshold:
                return RuleResult(rule_code=self.code, matched=False,
                                  reason="Tổng tiền mặt trong ngày không nằm trong dải sát ngưỡng báo cáo")
            if days < need:
                return RuleResult(rule_code=self.code, matched=False,
                                  reason=f"{days}/{need} ngày có tổng tiền mặt sát ngưỡng trong {p['W_days']} ngày")
            return RuleResult(
                rule_code=self.code, matched=True, contribution=self.weight,
                matched_signals={"structuring_channel": "CASH", "near_threshold_days": days,
                                 "day_total": str(context.cash_day_total), "threshold": str(threshold),
                                 "band_floor": str(floor), "window_days": p["W_days"]},
                reason=f"{days} ngày trong {p['W_days']} ngày có tổng tiền mặt sát dưới {threshold}",
            )

        if context.structuring_kind == "EFT":
            threshold = Decimal(str(p["T_eft_amount"]))
            floor = threshold * ratio
            count, need = context.near_threshold_eft_count, int(p["N_count"])
            if not floor <= context.amount < threshold:
                return RuleResult(rule_code=self.code, matched=False,
                                  reason="Số tiền không nằm trong dải sát ngưỡng báo cáo chuyển tiền điện tử")
            if count < need:
                return RuleResult(rule_code=self.code, matched=False,
                                  reason=f"{count}/{need} lệnh sát ngưỡng trong {p['W_hours']} giờ")
            return RuleResult(
                rule_code=self.code, matched=True, contribution=self.weight,
                matched_signals={"structuring_channel": "EFT", "near_threshold_count": count,
                                 "threshold": str(threshold), "band_floor": str(floor),
                                 "window_hours": p["W_hours"]},
                reason=f"{count} lệnh chuyển tiền sát dưới {threshold} trong {p['W_hours']} giờ",
            )

        return RuleResult(rule_code=self.code, matched=False,
                          reason="Loại giao dịch không thuộc diện ngưỡng báo cáo")


class TM05DeviationFromBaseline(BaseRule):
    """Lệch hành vi so với baseline lịch sử của khách hàng."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if not context.baseline.has_enough_history:
            return self._no_evidence("Chưa đủ lịch sử giao dịch để tính baseline đáng tin cậy")

        b_std_dev = Decimal(str(self.parameters["B_std_dev"]))
        k_min_signals = int(self.parameters["K_min_signals"])

        if context.baseline.stddev_amount == 0:
            return self._no_evidence("Độ lệch chuẩn baseline bằng 0, không so sánh được")

        deviation = abs(context.amount - context.baseline.mean_amount) / context.baseline.stddev_amount

        # Đếm tín hiệu bổ sung: thiết bị mới, IP mới, giờ bất thường...
        extra_signals = []
        if context.device_is_new:
            extra_signals.append("new_device")
        if context.ip_is_new:
            extra_signals.append("new_ip")
        hour = context.occurred_at.astimezone(ZoneInfo(self.parameters['timezone'])).hour
        if hour in self.parameters['unusual_hours']:
            extra_signals.append("unusual_hour")

        matched = deviation >= b_std_dev and len(extra_signals) >= k_min_signals
        if not matched:
            return RuleResult(
                rule_code=self.code, matched=False,
                reason=f"Lệch {deviation:.2f} std-dev, {len(extra_signals)}/{k_min_signals} tín hiệu bổ sung",
            )

        return RuleResult(
            rule_code=self.code,
            matched=True,
            contribution=self.weight,
            matched_signals={"deviation_std": float(deviation), "extra_signals": extra_signals},
            reason=f"Giao dịch lệch {deviation:.2f} lần độ lệch chuẩn, kèm {extra_signals}",
        )


# ---------------------------------------------------------------------------
# TM-02, TM-03, TM-04 — implement đầy đủ
# ---------------------------------------------------------------------------
class TM02PassThrough(BaseRule):
    """Chuyển ra gần hết ngay sau khi nhận vào (pass-through / layering)."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if context.source_account_id is None:
            return self._no_evidence('Giao dịch hiện tại không phải dòng tiền ra')
        if context.transaction_type not in OUTFLOW_TYPES:
            return RuleResult(rule_code=self.code, matched=False,
                               reason="Giao dịch hiện tại là thanh toán, không phải lệnh chuyển/rút tiền")
        if context.inbound_window.total_amount <= 0:
            return self._no_evidence("Không có dòng tiền vào trong cửa sổ để so sánh")
        t_min = Decimal(str(self.parameters["T_min_amount"]))
        if context.inbound_window.total_amount < t_min:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Tổng tiền nhận vào {context.inbound_window.total_amount} dưới mức xét {t_min}")

        r_ratio = Decimal(str(self.parameters["R_ratio"]))

        # Cộng cả giao dịch hiện tại vào chiều tương ứng của nó trước khi tính tỉ lệ,
        # vì context chỉ chứa lịch sử TRƯỚC occurred_at (không bao gồm giao dịch đang xét).
        outbound_total = context.outbound_window.total_amount
        if context.source_account_id is not None:
            outbound_total += context.amount

        ratio = outbound_total / context.inbound_window.total_amount
        r_max = Decimal(str(self.parameters["R_max_ratio"]))

        if ratio > r_max:
            # Tiền ra gấp nhiều lần tiền vừa nhận là tiền sẵn có của tài khoản, không phải chuyển tiếp.
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Tiền chuyển ra gấp {ratio:.1f} lần tiền nhận vào — không phải chuyển tiếp")
        matched = ratio >= r_ratio
        if not matched:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Tỉ lệ chuyển ra/nhận vào {ratio:.2f} < ngưỡng {r_ratio}")

        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"outbound_total": str(outbound_total), "inbound_total": str(context.inbound_window.total_amount),
                             "ratio": float(ratio)},
            reason=f"Chuyển ra {ratio:.0%} số tiền vừa nhận vào trong cửa sổ theo dõi",
        )


class TM03FunnelAccount(BaseRule):
    """Gom tiền từ nhiều nguồn (funnel) rồi rút/chuyển đi."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        n_senders = int(self.parameters["N_senders"])
        r_ratio = Decimal(str(self.parameters["R_ratio"]))

        if context.inbound_window.distinct_counterparties < n_senders:
            return RuleResult(
                rule_code=self.code, matched=False,
                reason=f"Chỉ {context.inbound_window.distinct_counterparties}/{n_senders} người gửi phân biệt",
            )
        if context.inbound_window.total_amount <= 0:
            return self._no_evidence("Đủ số người gửi nhưng không có dữ liệu tổng tiền vào")

        # Rule chỉ có ý nghĩa khi giao dịch ĐANG XÉT là dòng tiền THOÁT RA khỏi tài khoản gom
        if context.source_account_id is None or context.transaction_type not in OUTFLOW_TYPES:
            return RuleResult(rule_code=self.code, matched=False,
                               reason="Giao dịch hiện tại không phải dòng tiền ra khỏi tài khoản gom")
        t_min = Decimal(str(self.parameters["T_min_amount"]))
        if context.inbound_window.total_amount < t_min:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Tổng tiền gom {context.inbound_window.total_amount} dưới mức xét {t_min}")

        outbound_total = context.outbound_window.total_amount + context.amount
        ratio = outbound_total / context.inbound_window.total_amount
        r_max = Decimal(str(self.parameters["R_max_ratio"]))

        if ratio > r_max:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Tiền chuyển ra gấp {ratio:.1f} lần tiền gom được — không phải tẩu tán tiền gom")
        matched = ratio >= r_ratio
        if not matched:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Đủ người gửi nhưng tỉ lệ thoát ra {ratio:.2f} < ngưỡng {r_ratio}")

        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"distinct_senders": context.inbound_window.distinct_counterparties, "exit_ratio": float(ratio)},
            reason=f"{context.inbound_window.distinct_counterparties} người gửi dồn vào, {ratio:.0%} đã thoát ra",
        )


class TM04CircularFlow(BaseRule):
    """Chu trình chuyển tiền khép kín A -> B -> ... -> A, dò trên đồ thị cục bộ
    do Context Builder cung cấp sẵn (context.local_graph_edges)."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if context.source_account_id is None or context.destination_account_id is None:
            return self._no_evidence("Không có đủ tài khoản nguồn và nhận để dò chu trình")
        if context.transaction_type != "TRANSFER":
            return RuleResult(rule_code=self.code, matched=False, reason="Chỉ xét chu trình chuyển khoản")
        t_min = Decimal(str(self.parameters["T_min_amount"]))
        if context.amount < t_min:
            return RuleResult(rule_code=self.code, matched=False, reason=f"Số tiền dưới mức xét {t_min}")
        if not context.local_graph_edges:
            return RuleResult(rule_code=self.code, matched=False, reason="Không có đồ thị giao dịch cục bộ để dò")

        max_depth = int(self.parameters["N_max_depth"])
        min_ratio = Decimal(str(self.parameters["R_value_ratio"]))
        start = str(context.source_account_id)
        destination = str(context.destination_account_id)
        adjacency: dict[str, list[tuple[str, Decimal]]] = {}
        for src, dst, amount in context.local_graph_edges:
            adjacency.setdefault(src, []).append((dst, Decimal(str(amount))))

        # Chu trình phải chứa chính giao dịch hiện tại (start → destination) và mọi chặng giữ
        # giá trị tương đương: tiền "đi một vòng", không phải các khoản thanh toán độc lập
        # (lương, mua hàng, trả nhà cung cấp...) tình cờ nối thành vòng.
        found = None
        stack = [(destination, [start, destination], [Decimal(context.amount)])]
        while stack and found is None:
            node, path, amounts = stack.pop()
            if len(path) - 1 >= max_depth:
                continue
            for neighbor, amount in adjacency.get(node, []):
                chain = amounts + [amount]
                if min(chain) / max(chain) < min_ratio:
                    continue
                if neighbor == start:
                    found = (path + [start], chain)
                    break
                if neighbor not in path:
                    stack.append((neighbor, path + [neighbor], chain))
        if found is None:
            if context.graph_truncated:
                return self._no_evidence('Đồ thị vượt giới hạn cạnh; chưa thể kết luận không có chu trình')
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Không có chu trình giữ giá trị quay lại tài khoản nguồn trong {max_depth} bước")

        cycle_path, chain = found
        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"cycle_path": cycle_path, "cycle_amounts": [str(a) for a in chain],
                             "value_ratio": float(min(chain) / max(chain))},
            reason=f"Phát hiện chu trình khép kín {len(cycle_path) - 1} chặng, giữ {min(chain) / max(chain):.0%} giá trị",
        )


class TM06GeographicRisk(BaseRule):
    """Tài khoản/khách hàng nhận, quốc gia truy cập hoặc thiết bị giao dịch nằm trong watchlist,
    kèm tín hiệu truy cập bất thường."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        if not (context.is_watchlisted_country or context.is_watchlisted_destination
                or context.is_watchlisted_device):
            return RuleResult(rule_code=self.code, matched=False, reason="Không liên quan mục nào trong danh sách theo dõi")

        k_min_signals = int(self.parameters["K_min_signals"])
        extra_signals = []
        if context.device_is_new:
            extra_signals.append("new_device")
        if context.ip_is_new:
            extra_signals.append("new_ip")

        matched = len(extra_signals) >= k_min_signals
        if not matched:
            return RuleResult(rule_code=self.code, matched=False,
                               reason=f"Chỉ {len(extra_signals)}/{k_min_signals} tín hiệu bổ sung")
        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"extra_signals": extra_signals,
                             "watchlisted_destination": context.is_watchlisted_destination,
                             "watchlisted_country": context.is_watchlisted_country,
                             "watchlisted_device": context.is_watchlisted_device},
            reason=f"Đối tượng trong danh sách theo dõi kèm {extra_signals}",
            watchlist_hit=True,
        )


class TM07NewAccountHighVolume(BaseRule):
    """Tài khoản mới mở nhưng có khối lượng giao dịch lớn — mô hình tài khoản thuê, mua bán
    dùng để nhận rồi tẩu tán tiền."""

    def evaluate(self, context: RiskContext) -> RuleResult:
        p = self.parameters
        activity = context.new_account_activity
        if not activity:
            return RuleResult(rule_code=self.code, matched=False,
                              reason=f"Không có tài khoản mở trong {p['N_account_age_days']} ngày gần đây")
        need_count, need_total = int(p["N_count"]), Decimal(str(p["T_volume_amount"]))
        hits = [a for a in activity if a["count"] >= need_count and a["total"] >= need_total]
        if not hits:
            top = max(activity, key=lambda a: a["total"])
            return RuleResult(rule_code=self.code, matched=False,
                              reason=f"Tài khoản mở {top['age_days']} ngày: {top['count']}/{need_count} giao dịch, "
                                     f"tổng {top['total']} trong {p['W_hours']} giờ")
        best = max(hits, key=lambda a: a["total"])
        return RuleResult(
            rule_code=self.code, matched=True, contribution=self.weight,
            matched_signals={"account_number": best["account_number"], "account_age_days": best["age_days"],
                             "window_count": best["count"], "window_total": str(best["total"]),
                             "window_hours": p["W_hours"]},
            reason=f"Tài khoản mở {best['age_days']} ngày có {best['count']} giao dịch, tổng {best['total']}",
        )
