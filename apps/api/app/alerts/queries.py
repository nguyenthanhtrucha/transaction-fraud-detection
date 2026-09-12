"""Read models for the alert queue, alert detail and score explanation."""
from uuid import UUID

from sqlalchemy import case as sql_case, func
from sqlalchemy.orm import Session, aliased

from app.core.errors import Invalid, NotFound
from app.core.read_helpers import ALERT_SLA_HOURS, corridor, sla_hours_remaining
from app.db.models import Account, Alert, AuditLog, Case, Customer, Transaction, TransactionRuleMatch, User
from app.transactions.queries import customer_block, matched_rules_for, search_filter

_SEVERITY_ORDER = sql_case({'CRITICAL': 4, 'HIGH': 3, 'MEDIUM': 2, 'LOW': 1}, value=Alert.severity, else_=0)
ALERT_STATUSES = {'OPEN', 'IN_REVIEW', 'ESCALATED', 'DISMISSED', 'CLOSED'}


def parse_statuses(raw: str | None) -> list[str]:
    """`status_filter` nhận một hoặc nhiều trạng thái, phân tách bằng dấu phẩy."""
    if not raw:
        return []
    values = [s.strip().upper() for s in raw.split(",") if s.strip()]
    invalid = [s for s in values if s not in ALERT_STATUSES]
    if invalid:
        raise Invalid(f"Trạng thái không hợp lệ: {', '.join(invalid)}")
    return values


def enriched_row(alert, tx, src_cus, dst_cus, assignee_username, rule_count, case_code) -> dict:
    primary = src_cus or dst_cus
    src_country = src_cus.country_code if src_cus else None
    dst_country = dst_cus.country_code if dst_cus else (tx.ip_country_code if tx else None)
    return {
        "alert_id": str(alert.alert_id),
        "alert_code": alert.alert_code,
        "severity": alert.severity,
        "status": alert.status,
        "created_at": alert.created_at,
        "resolved_at": alert.resolved_at,
        "transaction_id": str(alert.transaction_id),
        "transaction_ref": tx.transaction_ref if tx else None,
        "transaction_type": tx.transaction_type if tx else None,
        "risk_score": float(tx.risk_score) if tx and tx.risk_score is not None else None,
        "risk_level": tx.risk_level if tx else None,
        "amount": str(tx.amount) if tx else None,
        "currency": tx.currency if tx else None,
        "customer_name": primary.full_name if primary else None,
        "customer_code": primary.customer_code if primary else None,
        "corridor": corridor(src_country, dst_country),
        "matched_rule_count": rule_count,
        "assigned_to": str(alert.assigned_to) if alert.assigned_to else None,
        "assignee_username": assignee_username,
        "sla_hours_remaining": sla_hours_remaining(alert.created_at, ALERT_SLA_HOURS),
        "case_id": str(alert.case_id) if alert.case_id else None,
        "case_code": case_code,
    }


def joined_alerts(db: Session):
    SrcAcc, DstAcc = aliased(Account), aliased(Account)
    SrcCus, DstCus = aliased(Customer), aliased(Customer)
    Assignee = aliased(User)
    query = (
        db.query(Alert, Transaction, SrcCus, DstCus, Assignee.username)
        .join(Transaction, Alert.transaction_id == Transaction.transaction_id)
        .outerjoin(SrcAcc, Transaction.source_account_id == SrcAcc.account_id)
        .outerjoin(DstAcc, Transaction.destination_account_id == DstAcc.account_id)
        .outerjoin(SrcCus, SrcAcc.customer_id == SrcCus.customer_id)
        .outerjoin(DstCus, DstAcc.customer_id == DstCus.customer_id)
        .outerjoin(Assignee, Alert.assigned_to == Assignee.user_id)
    )
    return query, SrcAcc, DstAcc, SrcCus, DstCus


def _rule_counts(db: Session, transaction_ids) -> dict:
    if not transaction_ids:
        return {}
    return dict(
        db.query(TransactionRuleMatch.transaction_id, func.count(TransactionRuleMatch.match_id))
        .filter(TransactionRuleMatch.transaction_id.in_(transaction_ids))
        .group_by(TransactionRuleMatch.transaction_id).all()
    )


def _case_codes(db: Session, case_ids) -> dict:
    ids = [c for c in case_ids if c]
    if not ids:
        return {}
    return dict(db.query(Case.case_id, Case.case_code).filter(Case.case_id.in_(ids)).all())


def list_alerts(db: Session, *, status_filter=None, severity=None, assigned_to=None, unassigned=None, q=None,
                envelope=False, limit=200, offset=0):
    """Không có `envelope` → trả mảng (tương thích cũ). `envelope=true` → trả
    `{items, total, limit, offset, by_severity}`; `by_severity` đếm theo cùng bộ lọc
    nhưng bỏ qua `severity` để thanh lọc mức rủi ro hiển thị số đúng."""
    statuses = parse_statuses(status_filter)
    query, SrcAcc, DstAcc, SrcCus, DstCus = joined_alerts(db)
    if statuses:
        query = query.filter(Alert.status.in_(statuses))
    if assigned_to:
        query = query.filter(Alert.assigned_to == assigned_to)
    if unassigned is True:
        query = query.filter(Alert.assigned_to.is_(None))
    if q and q.strip():
        query = query.filter(search_filter(
            q, codes=[Alert.alert_code, Transaction.transaction_ref],
            accounts=[SrcAcc.account_number, DstAcc.account_number],
            customers=[SrcCus.customer_code, DstCus.customer_code],
            names=[SrcCus.full_name, DstCus.full_name]))

    by_severity = None
    if envelope:
        by_severity = dict(query.with_entities(Alert.severity, func.count(Alert.alert_id))
                           .group_by(Alert.severity).all())
    if severity:
        query = query.filter(Alert.severity == severity)
    total = query.with_entities(func.count(Alert.alert_id)).scalar() if envelope else None

    rows = (query.order_by(_SEVERITY_ORDER.desc(), Alert.created_at.asc(), Alert.alert_id)
            .offset(offset).limit(limit).all())
    counts = _rule_counts(db, [r[0].transaction_id for r in rows])
    cases = _case_codes(db, [r[0].case_id for r in rows])
    items = [enriched_row(a, tx, src_cus, dst_cus, username, counts.get(a.transaction_id, 0), cases.get(a.case_id))
             for a, tx, src_cus, dst_cus, username in rows]
    if not envelope:
        return items
    return {"items": items, "total": total or 0, "limit": limit, "offset": offset, "by_severity": by_severity or {}}


def alert_detail(db: Session, alert_id: UUID) -> dict:
    record = joined_alerts(db)[0].filter(Alert.alert_id == alert_id).first()
    if not record:
        raise NotFound("Không tìm thấy cảnh báo")
    alert, tx, src_cus, dst_cus, assignee_username = record
    src_acc = db.get(Account, tx.source_account_id) if tx.source_account_id else None
    dst_acc = db.get(Account, tx.destination_account_id) if tx.destination_account_id else None
    assignee = db.get(User, alert.assigned_to) if alert.assigned_to else None
    case = db.get(Case, alert.case_id) if alert.case_id else None
    matched_rules = matched_rules_for(db, tx.transaction_id)

    audit_rows = (
        db.query(AuditLog, User.username)
        .outerjoin(User, AuditLog.user_id == User.user_id)
        .filter(AuditLog.target_table == "alerts", AuditLog.target_id == str(alert_id))
        .order_by(AuditLog.created_at.desc()).limit(50).all()
    )
    timeline = [{
        "action": row.action, "actor_username": username, "reason": row.reason,
        "created_at": row.created_at, "before_value": row.before_value, "after_value": row.after_value,
    } for row, username in audit_rows]

    primary = src_cus or dst_cus
    base = enriched_row(alert, tx, src_cus, dst_cus, assignee_username, len(matched_rules),
                        case.case_code if case else None)
    base.update({
        "dismiss_reason": alert.dismiss_reason,
        "assignee_full_name": assignee.full_name if assignee else None,
        "customer_risk_multiplier": float(tx.customer_risk_multiplier)
        if tx.customer_risk_multiplier is not None else None,
        "scoring_config": tx.scoring_config,
        "scored_at": tx.scored_at,
        "transaction": {
            "transaction_id": str(tx.transaction_id),
            "transaction_ref": tx.transaction_ref,
            "occurred_at": tx.occurred_at,
            "amount": str(tx.amount),
            "currency": tx.currency,
            "transaction_type": tx.transaction_type,
            "channel": tx.channel,
            "description": tx.description,
            "status": tx.status,
            "regulatory_flags": list(tx.regulatory_flags or []),
            "source_account": src_acc.account_number if src_acc else None,
            "destination_account": dst_acc.account_number if dst_acc else None,
            "ip_address": str(tx.ip_address) if tx.ip_address else None,
            "ip_country_code": tx.ip_country_code,
        },
        "customer": customer_block(db, primary),
        "counterparty_name": dst_cus.full_name if (src_cus and dst_cus) else None,
        "matched_rules": matched_rules,
        "timeline": timeline,
    })
    return base


def explanation(db: Session, alert_id: UUID) -> dict:
    """Bằng chứng trực tiếp cho NFR-05: điểm, mức, rule khớp, version, đóng góp."""
    alert = db.get(Alert, alert_id)
    if not alert:
        raise NotFound("Không tìm thấy cảnh báo")
    tx = db.get(Transaction, alert.transaction_id)
    return {
        "alert_id": str(alert.alert_id),
        "alert_code": alert.alert_code,
        "status": alert.status,
        "transaction_id": str(tx.transaction_id),
        "transaction_ref": tx.transaction_ref,
        "risk_score": float(tx.risk_score) if tx.risk_score is not None else None,
        "risk_level": tx.risk_level,
        "customer_risk_multiplier": float(tx.customer_risk_multiplier)
        if tx.customer_risk_multiplier is not None else None,
        "scoring_config": tx.scoring_config,
        "matched_rules": matched_rules_for(db, tx.transaction_id),
    }
