"""Read models for the case list and the investigation workspace."""
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session, aliased

from app.core.errors import Invalid, NotFound
from app.core.read_helpers import CASE_SLA_HOURS, sla_hours_remaining
from app.db.models import Alert, Case, CaseActivity, Customer, Transaction, TransactionRuleMatch, User
from app.transactions.queries import customer_block

CASE_STATUS = ("OPEN", "INVESTIGATING", "PENDING_APPROVAL", "CLOSED")
_SEVERITY_RANK = {'LOW': 1, 'MEDIUM': 2, 'HIGH': 3, 'CRITICAL': 4}


def public_case(case) -> dict:
    return {key: getattr(case, key) for key in ('case_id', 'case_code', 'customer_id', 'opened_by', 'status',
                                                'conclusion', 'approved_by', 'opened_at', 'closed_at')}


def _alert_summaries(db: Session, case_ids) -> dict:
    """case_id -> danh sách cảnh báo (kèm giao dịch) theo thứ tự thời gian."""
    if not case_ids:
        return {}
    rows = (
        db.query(Alert, Transaction)
        .join(Transaction, Alert.transaction_id == Transaction.transaction_id)
        .filter(Alert.case_id.in_(case_ids))
        .order_by(Alert.created_at, Alert.alert_id).all()
    )
    rule_counts = dict(
        db.query(TransactionRuleMatch.transaction_id, func.count(TransactionRuleMatch.match_id))
        .filter(TransactionRuleMatch.transaction_id.in_([tx.transaction_id for _, tx in rows]))
        .group_by(TransactionRuleMatch.transaction_id).all()
    ) if rows else {}
    out: dict = {}
    for alert, tx in rows:
        out.setdefault(alert.case_id, []).append({
            "alert_id": str(alert.alert_id), "alert_code": alert.alert_code,
            "severity": alert.severity, "status": alert.status, "created_at": alert.created_at,
            "transaction_id": str(tx.transaction_id), "transaction_ref": tx.transaction_ref,
            "transaction_type": tx.transaction_type, "amount": str(tx.amount), "currency": tx.currency,
            "risk_score": float(tx.risk_score) if tx.risk_score is not None else None,
            "risk_level": tx.risk_level, "matched_rule_count": rule_counts.get(tx.transaction_id, 0),
        })
    return out


def _enriched(case, customer, opener_username, approver_username, alerts) -> dict:
    row = public_case(case)
    top = max(alerts, key=lambda a: (_SEVERITY_RANK.get(a["severity"], 0), a["risk_score"] or 0)) if alerts else None
    primary = alerts[0] if alerts else None
    row.update({
        "opened_by_username": opener_username,
        "approved_by_username": approver_username,
        "alert_id": primary["alert_id"] if primary else None,
        "alert_count": len(alerts),
        "alert_severity": top["severity"] if top else None,
        "risk_score": top["risk_score"] if top else None,
        "risk_level": top["risk_level"] if top else None,
        "amount": primary["amount"] if primary else None,
        "currency": primary["currency"] if primary else None,
        "customer_name": customer.full_name if customer else None,
        "customer_code": customer.customer_code if customer else None,
        "matched_rule_count": sum(a["matched_rule_count"] for a in alerts),
        "sla_hours_remaining": sla_hours_remaining(case.opened_at, CASE_SLA_HOURS),
        "title": f"{customer.full_name} — {len(alerts)} cảnh báo" if customer else case.case_code,
    })
    return row


def _joined_query(db: Session):
    Opener, Approver = aliased(User), aliased(User)
    return (
        db.query(Case, Customer, Opener.username, Approver.username)
        .join(Customer, Case.customer_id == Customer.customer_id)
        .outerjoin(Opener, Case.opened_by == Opener.user_id)
        .outerjoin(Approver, Case.approved_by == Approver.user_id)
    )


def list_cases(db: Session, *, alert_id=None, status=None, owned_by=None, limit=50, offset=0) -> list[dict]:
    query = _joined_query(db)
    if alert_id:
        query = query.filter(Case.case_id == db.query(Alert.case_id).filter(Alert.alert_id == alert_id).scalar_subquery())
    if status:
        if status not in CASE_STATUS:
            raise Invalid("Trạng thái hồ sơ không hợp lệ")
        query = query.filter(Case.status == status)
    if owned_by:
        query = query.filter(Case.opened_by == owned_by)
    records = query.order_by(Case.opened_at.desc(), Case.case_id).offset(offset).limit(limit).all()
    alerts = _alert_summaries(db, [rec[0].case_id for rec in records])
    return [_enriched(case, customer, opener, approver, alerts.get(case.case_id, []))
            for case, customer, opener, approver in records]


def case_detail(db: Session, case_id: UUID) -> dict:
    record = _joined_query(db).filter(Case.case_id == case_id).first()
    if not record:
        raise NotFound('Không tìm thấy hồ sơ')
    case, customer, opener, approver = record
    alerts = _alert_summaries(db, [case.case_id]).get(case.case_id, [])
    row = _enriched(case, customer, opener, approver, alerts)
    activities = (
        db.query(CaseActivity, User.username)
        .outerjoin(User, CaseActivity.actor_id == User.user_id)
        .filter(CaseActivity.case_id == case_id)
        .order_by(CaseActivity.created_at.desc()).limit(100).all()
    )
    row["activities"] = [{
        "activity_id": str(a.activity_id), "activity_type": a.activity_type,
        "content": a.content, "actor_username": username, "created_at": a.created_at,
    } for a, username in activities]
    row["alerts"] = alerts
    row["alert"] = alerts[0] if alerts else None
    row["customer"] = customer_block(db, customer)
    return row
