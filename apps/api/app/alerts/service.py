"""Alert triage: claim, dismiss, escalate to a case.

Claiming, analysing and opening a case is Analyst work. An alert someone has claimed
is handled by that person only — no role acts on another's behalf. Every change is
audited in the same database transaction and published to the console after commit.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.errors import Conflict, Forbidden, NotFound
from app.core.lifecycle import require_transition, transition
from app.db.models import Account, Alert, Case, CaseActivity, Transaction, User
from app.realtime import events


def _locked_alert(db: Session, alert_id) -> Alert:
    alert = db.get(Alert, alert_id, with_for_update=True)
    if not alert:
        raise NotFound("Không tìm thấy cảnh báo")
    return alert


def _ensure_handler(alert: Alert, user: User) -> None:
    if alert.assigned_to is not None and alert.assigned_to != user.user_id:
        raise Forbidden("Cảnh báo này đang do người khác xử lý")


def _claim(db: Session, alert: Alert, user: User, reason: str | None = None) -> None:
    """OPEN → IN_REVIEW và gán cho người thực hiện, có ghi dấu vết kiểm toán."""
    before = {"status": alert.status}
    transition("alert", alert, "IN_REVIEW")
    alert.assigned_to = user.user_id
    write_audit(db, user_id=user.user_id, action="ACKNOWLEDGE_ALERT", target_table="alerts",
                target_id=str(alert.alert_id), target_code=alert.alert_code, before_value=before,
                after_value={"status": alert.status}, reason=reason)


def _summary(alert: Alert) -> dict:
    return {"alert_id": str(alert.alert_id), "alert_code": alert.alert_code, "status": alert.status}


def acknowledge(db: Session, alert_id, user: User) -> dict:
    alert = _locked_alert(db, alert_id)
    if alert.status != "OPEN":
        raise Conflict(f"Không thể tiếp nhận cảnh báo ở trạng thái {alert.status}")
    _claim(db, alert, user)
    db.commit()
    events.publish({"type": "alert.updated", "alert_id": str(alert_id), "status": alert.status})
    return _summary(alert)


def dismiss(db: Session, alert_id, reason: str, user: User) -> dict:
    alert = _locked_alert(db, alert_id)
    if alert.status != "IN_REVIEW":
        raise Conflict(f"Không thể bỏ qua cảnh báo ở trạng thái {alert.status}")
    _ensure_handler(alert, user)
    before = {"status": alert.status}
    transition("alert", alert, "DISMISSED")
    alert.dismiss_reason = reason
    alert.resolved_at = datetime.now(timezone.utc)
    write_audit(db, user_id=user.user_id, action="DISMISS_ALERT", target_table="alerts",
                target_id=str(alert_id), target_code=alert.alert_code, before_value=before,
                after_value={"status": alert.status}, reason=reason)
    db.commit()
    events.publish({"type": "alert.updated", "alert_id": str(alert_id), "status": alert.status})
    return _summary(alert)


def subject_customer_id(db: Session, alert: Alert):
    """Khách hàng được điều tra: chủ tài khoản nguồn (hoặc tài khoản nhận nếu là nộp tiền mặt)."""
    tx = db.get(Transaction, alert.transaction_id)
    account = db.get(Account, tx.source_account_id or tx.destination_account_id)
    return account.customer_id


def open_case(db: Session, alert_id, user: User) -> dict:
    """Mở hồ sơ điều tra cho khách hàng của cảnh báo. Khoá hàng cảnh báo và CHECK
    chk_alert_case bảo đảm một cảnh báo chỉ thuộc một hồ sơ.

    Cảnh báo còn OPEN được tự động nhận cho người mở vụ việc trước khi chuyển cấp —
    vòng đời vẫn đi đủ OPEN → IN_REVIEW → ESCALATED và cả hai bước đều được kiểm toán."""
    alert = _locked_alert(db, alert_id)
    if alert.case_id is not None:
        raise Conflict("Cảnh báo này đã có hồ sơ điều tra")
    if alert.status == "OPEN":
        _claim(db, alert, user, reason="Tự động nhận khi mở vụ việc")
    else:
        _ensure_handler(alert, user)
    require_transition("alert", alert.status, "ESCALATED")

    case = Case(customer_id=subject_customer_id(db, alert), opened_by=user.user_id, status="OPEN")
    db.add(case)
    db.flush()
    db.add(CaseActivity(case_id=case.case_id, actor_id=user.user_id, activity_type="STATUS_CHANGE",
                        content=f"Mở hồ sơ điều tra từ cảnh báo {alert.alert_code}"))
    transition("alert", alert, "ESCALATED")
    alert.case_id = case.case_id
    write_audit(db, user_id=user.user_id, action="OPEN_CASE", target_table="cases",
                target_id=str(case.case_id), target_code=case.case_code,
                after_value={"alert_id": str(alert_id), "alert_code": alert.alert_code})
    db.commit()
    events.publish({"type": "case.opened", "case_id": str(case.case_id), "alert_id": str(alert_id),
                    "status": case.status})
    events.publish({"type": "alert.updated", "alert_id": str(alert_id), "status": alert.status})
    return {"case_id": str(case.case_id), "case_code": case.case_code, "alert_id": str(alert_id),
            "status": case.status}
