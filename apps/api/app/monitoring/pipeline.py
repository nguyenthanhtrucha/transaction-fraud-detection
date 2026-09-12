"""
Alert generator — nối toàn bộ pipeline đánh giá một giao dịch:
Context Builder -> Rule Engine -> Risk Scoring -> quyết định sinh Alert.

Đây là hàm mà worker (job queue) gọi cho mỗi giao dịch PENDING.
Toàn bộ ghi CSDL nằm trong MỘT transaction (Task 7.4 / NFR-07).
"""
import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from app.core.lifecycle import transition

from app.db.models import Alert, Transaction, TransactionRuleMatch
from app.monitoring.context_builder import build_context
from app.rules.engine import evaluate_all_rules
from app.monitoring import system_config
from app.monitoring.risk_scoring import apply_group_weights, compute_risk_score, to_risk_level

logger = logging.getLogger("tmfd.alert_generator")


def evaluate_transaction(db: Session, transaction_id, alert_threshold: Decimal, *, commit: bool = True,
                         evaluated_at: datetime | None = None) -> dict:
    """
    Thực hiện toàn bộ pipeline cho một giao dịch. Trả về dict tóm tắt kết quả.
    Gọi hàm này bên trong worker; caller chịu trách nhiệm publish sự kiện
    realtime SAU KHI hàm này commit thành công (không publish trước commit).

    `evaluated_at` chỉ dùng khi nạp lại lịch sử (backfill): mốc chấm điểm/cảnh báo
    được đặt theo thời điểm nhận giao dịch thay vì giờ chạy công cụ nạp.
    """
    tx = db.get(Transaction, transaction_id, with_for_update=True)
    if tx is None:
        raise ValueError(f"Không tìm thấy giao dịch {transaction_id}")

    if tx.status in {"APPROVED", "FLAGGED"}:
        result = {"transaction_id": str(tx.transaction_id), "status": tx.status,
                  "risk_score": float(tx.risk_score), "risk_level": tx.risk_level,
                  "alert_created": False, "skipped": True}
        if commit:
            db.commit()  # release the row lock on duplicate delivery
        return result
    transition("transaction", tx, "PROCESSING")
    db.flush()

    context = build_context(db, tx)
    rule_results = evaluate_all_rules(db, context)

    # Cấu hình Admin chỉnh trên "Ngưỡng & trọng số": hệ số nhóm + ranh giới mức.
    scoring = system_config.scoring_config(db)
    rule_groups = {code: cfg.get("group") for code, cfg in context.rule_snapshots.items()}
    apply_group_weights(rule_results, rule_groups, scoring["group_weights"])

    score, breakdown = compute_risk_score(rule_results, context.customer_risk_level)
    level = to_risk_level(score, scoring["risk_levels"])
    stamp = evaluated_at or datetime.now(timezone.utc)

    tx.risk_score = score
    tx.risk_level = level
    tx.customer_risk_multiplier = Decimal(str(breakdown["customer_risk_multiplier"]))
    # Lưu cấu hình đã dùng để giải thích điểm về sau, kể cả khi Admin đổi cấu hình.
    tx.scoring_config = {"alert_threshold": float(alert_threshold), **scoring}
    tx.regulatory_flags = list(context.regulatory_flags)
    tx.scored_at = stamp
    breakdown["scoring_config"] = tx.scoring_config

    # Bằng chứng rule được lưu theo giao dịch, kể cả khi điểm dưới ngưỡng cảnh báo.
    for r in rule_results:
        if r.matched:
            db.add(TransactionRuleMatch(
                transaction_id=tx.transaction_id,
                rule_code=r.rule_code,
                rule_version=r.rule_version if r.rule_version is not None else context.rule_snapshots[r.rule_code]['version'],
                contribution=Decimal(str(r.contribution)),
                matched_signals=r.matched_signals,
                created_at=stamp,
            ))

    alert_created = False
    alert_id = alert_code = None
    if score >= alert_threshold:
        transition("transaction", tx, "FLAGGED")
        row = db.execute(insert(Alert).values(
            transaction_id=tx.transaction_id, severity=level, status="OPEN",
            created_at=stamp, updated_at=stamp,
        ).on_conflict_do_nothing(index_elements=[Alert.transaction_id])
            .returning(Alert.alert_id, Alert.alert_code)).first()
        if row is not None:
            alert_id, alert_code = row.alert_id, row.alert_code
        alert_created = alert_id is not None
    else:
        transition("transaction", tx, "APPROVED")

    if commit:
        db.commit()

    return {
        "transaction_id": str(tx.transaction_id),
        "status": tx.status,
        "risk_score": float(score),
        "risk_level": level,
        "alert_created": alert_created,
        "alert_id": str(alert_id) if alert_created else None,
        "alert_code": alert_code,
        "transaction_ref": tx.transaction_ref,
        "breakdown": breakdown,
    }
