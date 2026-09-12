"""
Audit trail. `write_audit` is ALWAYS called inside the business transaction (it does
not commit) so the log and the change it describes can never diverge; the table is
append-only in PostgreSQL.
"""
import uuid
from datetime import datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.models import AuditLog, User


def write_audit(
    db: Session,
    *,
    user_id: uuid.UUID | None,
    action: str,
    target_table: str,
    target_id: str | None,
    target_code: str | None = None,
    before_value: dict | None = None,
    after_value: dict | None = None,
    reason: str | None = None,
    created_at: datetime | None = None,
) -> None:
    """`target_code` = mã nghiệp vụ đọc được của đối tượng (ALT-..., CASE-..., TM-01...).
    `created_at` chỉ dành cho công cụ nạp dữ liệu demo có mốc thời gian lịch sử."""
    entry = AuditLog(user_id=user_id, action=action, target_table=target_table, target_id=target_id,
                     target_code=target_code, before_value=before_value, after_value=after_value, reason=reason)
    if created_at is not None:
        entry.created_at = created_at
    db.add(entry)
    # KHÔNG commit ở đây — để caller kiểm soát biên transaction.


def list_audit_logs(db: Session, *, action=None, target_table=None, target_id=None, user_id=None, role=None,
                    q=None, since=None, limit=50, offset=0) -> list[dict]:
    query = db.query(AuditLog, User.username, User.full_name, User.role).outerjoin(User, AuditLog.user_id == User.user_id)
    for field, value in [('action', action), ('target_table', target_table),
                         ('target_id', target_id), ('user_id', user_id)]:
        if value is not None:
            query = query.filter(getattr(AuditLog, field) == value)
    if role:
        query = query.filter(User.role == role)
    if since:
        query = query.filter(AuditLog.created_at >= since)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(
            AuditLog.action.ilike(like),
            AuditLog.target_code == q.strip().upper(),
            AuditLog.target_code == q.strip(),
            AuditLog.reason.ilike(like),
            User.username.ilike(like),
        ))
    rows = query.order_by(AuditLog.created_at.desc(), AuditLog.audit_id).offset(offset).limit(limit).all()
    return [{
        'audit_id': str(r.audit_id),
        'user_id': str(r.user_id) if r.user_id else None,
        'actor_username': username,
        'actor_full_name': full_name,
        'actor_role': actor_role,
        'action': r.action,
        'target_table': r.target_table,
        'target_id': r.target_id,
        'target_code': r.target_code,
        'before_value': r.before_value,
        'after_value': r.after_value,
        'reason': r.reason,
        'created_at': r.created_at,
    } for r, username, full_name, actor_role in rows]
