"""Case investigation workflow: OPEN → INVESTIGATING → PENDING_APPROVAL → CLOSED.

The Analyst who opened the case investigates it and proposes a conclusion; other
Analysts only read it. A Compliance Officer other than the opener approves it
(maker-checker, also enforced by a database CHECK). Closing the case closes its
escalated alerts. Administrator configures the system and never decides a case.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.errors import Conflict, Forbidden, Invalid, NotFound
from app.core.lifecycle import require_transition, transition
from app.db.models import Alert, Case, CaseActivity, User
from app.realtime import events


def transition_case(db: Session, case_id, status: str, conclusion: str | None, user: User) -> dict:
    case = db.get(Case, case_id, with_for_update=True)
    if not case:
        raise NotFound("Không tìm thấy hồ sơ")
    require_transition("case", case.status, status)
    if status in ("INVESTIGATING", "PENDING_APPROVAL"):
        if user.role != "ANALYST":
            raise Forbidden("Chỉ Analyst được điều tra và trình kết luận vụ việc")
        # Như cảnh báo: vụ việc do Analyst đã mở phụ trách; Analyst khác chỉ xem.
        if user.user_id != case.opened_by:
            raise Forbidden("Chỉ Analyst phụ trách vụ việc được điều tra và trình kết luận")
    before = {"status": case.status, "conclusion": case.conclusion}
    if status == "PENDING_APPROVAL":
        if conclusion is None:
            raise Invalid("Phải có kết luận trước khi trình duyệt")
        case.conclusion = conclusion
    elif conclusion is not None:
        raise Invalid("Chỉ nhập kết luận khi trình duyệt")
    if status == "CLOSED":
        if user.role != "COMPLIANCE_OFFICER":
            raise Forbidden("Chỉ Compliance Officer được phê duyệt")
        if user.user_id == case.opened_by:
            raise Forbidden("Người mở hồ sơ không được tự phê duyệt")
        if not case.conclusion:
            raise Conflict("Hồ sơ chưa có kết luận")
        case.approved_by = user.user_id
        case.closed_at = datetime.now(timezone.utc)
        for alert in db.query(Alert).filter(Alert.case_id == case.case_id).with_for_update().all():
            if alert.status == "ESCALATED":
                transition("alert", alert, "CLOSED")
                alert.resolved_at = case.closed_at
    transition("case", case, status)
    db.add(CaseActivity(case_id=case_id, actor_id=user.user_id, activity_type="STATUS_CHANGE",
                        content=f"{before['status']} → {case.status}"))
    write_audit(db, user_id=user.user_id, action="TRANSITION_CASE", target_table="cases",
                target_id=str(case_id), target_code=case.case_code, before_value=before,
                after_value={"status": case.status, "conclusion": case.conclusion})
    db.commit()
    events.publish({"type": "case.updated", "case_id": str(case_id), "status": case.status})
    return {"case_id": str(case_id), "case_code": case.case_code, "status": case.status}
