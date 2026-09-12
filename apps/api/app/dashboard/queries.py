"""
Dashboard aggregates: transactions, alerts, risk levels, cases, STR/SAR and rule
effectiveness over a window of days. Daily series use Vietnamese business days.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core import regulatory
from app.core.read_helpers import business_day
from app.db.models import Alert, Case, StrSarReport, Transaction, TransactionRuleMatch

CONFIRMED = ('CONFIRMED_FRAUD', 'CONFIRMED_AML')


def _by_day(db: Session, column, since):
    """Số bản ghi theo ngày giờ Việt Nam (không phải ngày UTC của máy chủ CSDL)."""
    day = business_day(column)
    rows = db.query(day.label("day"), func.count()).filter(column >= since).group_by(day).order_by(day).all()
    return [{"date": str(value), "count": count} for value, count in rows]


def summary(db: Session, days: int) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=days)

    # --- Khối 1: giao dịch ---
    total_transactions = db.query(func.count(Transaction.transaction_id)).filter(
        Transaction.occurred_at >= since).scalar() or 0
    by_type = dict(
        db.query(Transaction.transaction_type, func.count(Transaction.transaction_id))
        .filter(Transaction.occurred_at >= since).group_by(Transaction.transaction_type).all()
    )
    # Nghĩa vụ báo cáo pháp lý (không phải cảnh báo rủi ro).
    regulatory_counts = {
        flag: db.query(func.count(Transaction.transaction_id)).filter(
            Transaction.occurred_at >= since, Transaction.regulatory_flags.any(flag)).scalar() or 0
        for flag in (regulatory.FLAG_LVTR_CASH, regulatory.FLAG_EFT_DOMESTIC)
    }

    # --- Khối 2: cảnh báo theo severity và status ---
    alerts_by_severity = dict(db.query(Alert.severity, func.count(Alert.alert_id))
                              .filter(Alert.created_at >= since).group_by(Alert.severity).all())
    alerts_by_status = dict(db.query(Alert.status, func.count(Alert.alert_id))
                            .filter(Alert.created_at >= since).group_by(Alert.status).all())
    open_alerts = db.query(func.count(Alert.alert_id)).filter(Alert.status == "OPEN").scalar() or 0
    # Phân bố mức rủi ro của chính các cảnh báo đang chờ xử lý (khớp với open_count).
    open_by_severity = dict(db.query(Alert.severity, func.count(Alert.alert_id))
                            .filter(Alert.status == "OPEN").group_by(Alert.severity).all())
    escalated_open = db.query(func.count(Alert.alert_id)).filter(Alert.status == "ESCALATED").scalar() or 0
    unassigned_open = db.query(func.count(Alert.alert_id)).filter(
        Alert.status.in_(["OPEN", "IN_REVIEW"]), Alert.assigned_to.is_(None)).scalar() or 0

    # --- Khối 3: phân bố mức độ rủi ro của giao dịch ---
    transactions_by_risk_level = dict(
        db.query(Transaction.risk_level, func.count(Transaction.transaction_id))
        .filter(Transaction.occurred_at >= since, Transaction.risk_level.isnot(None))
        .group_by(Transaction.risk_level).all()
    )
    avg_score_row = db.query(func.avg(Transaction.risk_score)).filter(
        Transaction.occurred_at >= since, Transaction.risk_score.isnot(None)).scalar()

    # --- Khối 4: hồ sơ điều tra và STR/SAR ---
    cases_by_status = dict(db.query(Case.status, func.count(Case.case_id)).group_by(Case.status).all())
    reports_by_status = dict(db.query(StrSarReport.status, func.count(StrSarReport.report_id))
                             .group_by(StrSarReport.status).all())

    # Hiệu quả rule: số lần khớp (kể cả dưới ngưỡng), số cảnh báo, tỉ lệ vào vụ việc và
    # tỉ lệ cảnh báo thuộc vụ việc được xác nhận gian lận/rửa tiền.
    rule_rows = (
        db.query(
            TransactionRuleMatch.rule_code,
            func.count(func.distinct(TransactionRuleMatch.transaction_id)).label('hit_count'),
            func.count(func.distinct(Alert.alert_id)).label('alert_count'),
            func.count(func.distinct(Alert.alert_id)).filter(Alert.case_id.isnot(None)).label('case_alerts'),
            func.count(func.distinct(Alert.alert_id)).filter(Case.conclusion.in_(CONFIRMED)).label('confirmed'),
        )
        .outerjoin(Alert, Alert.transaction_id == TransactionRuleMatch.transaction_id)
        .outerjoin(Case, Case.case_id == Alert.case_id)
        .filter(TransactionRuleMatch.created_at >= since)
        .group_by(TransactionRuleMatch.rule_code)
        .all()
    )
    effectiveness_by_rule = [{
        'rule_code': code,
        'hit_count': hits,
        'alert_count': alerts,
        'case_count': case_alerts,
        'alert_to_case_rate': round(case_alerts / alerts, 4) if alerts else None,
        'precision': round(confirmed / alerts, 4) if alerts else None,
    } for code, hits, alerts, case_alerts, confirmed in rule_rows]
    total_alerts = db.query(func.count(Alert.alert_id)).filter(Alert.created_at >= since).scalar() or 0
    total_case_alerts = db.query(func.count(Alert.alert_id)).filter(
        Alert.created_at >= since, Alert.case_id.isnot(None)).scalar() or 0
    total_confirmed = (db.query(func.count(Alert.alert_id)).join(Case, Case.case_id == Alert.case_id)
                       .filter(Alert.created_at >= since, Case.conclusion.in_(CONFIRMED)).scalar() or 0)

    return {
        "window_days": days,
        "transactions": {
            "total": total_transactions,
            "by_day": _by_day(db, Transaction.occurred_at, since),
            "by_type": by_type,
            "by_risk_level": transactions_by_risk_level,
            "average_risk_score": float(avg_score_row) if avg_score_row is not None else None,
            "regulatory": regulatory_counts,
        },
        "alerts": {
            "by_severity": alerts_by_severity,
            "by_status": alerts_by_status,
            "by_day": _by_day(db, Alert.created_at, since),
            "open_count": open_alerts,
            "open_by_severity": open_by_severity,
            "escalated_count": escalated_open,
            "unassigned_count": unassigned_open,
        },
        "cases": {
            "by_status": cases_by_status,
            "by_day": _by_day(db, Case.opened_at, since),
            "open_count": cases_by_status.get("OPEN", 0) + cases_by_status.get("INVESTIGATING", 0),
            "pending_approval_count": cases_by_status.get("PENDING_APPROVAL", 0),
        },
        "reports": {
            "by_status": reports_by_status,
            "draft_count": reports_by_status.get("DRAFT", 0),
            "submitted_count": reports_by_status.get("SUBMITTED", 0),
        },
        "effectiveness": {
            "alert_to_case_rate": round(total_case_alerts / total_alerts, 4) if total_alerts else None,
            "precision": round(total_confirmed / total_alerts, 4) if total_alerts else None,
            "by_rule": effectiveness_by_rule,
        },
    }
