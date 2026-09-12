"""HTTP route for the audit trail (Administrator and Compliance Officer)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime
from sqlalchemy.orm import Session

from app.audit.service import list_audit_logs as query_audit_logs
from app.db.session import get_db
from app.identity.permissions import require_roles

router = APIRouter(prefix='/audit-logs', tags=['audit'])


@router.get('')
def list_audit_logs(
    action: str | None = None,
    target_table: str | None = None,
    target_id: str | None = None,
    user_id: UUID | None = None,
    role: str | None = None,
    q: str | None = Query(default=None, max_length=128),
    since: AwareDatetime | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user=Depends(require_roles('ADMIN', 'COMPLIANCE_OFFICER')),
):
    return query_audit_logs(db, action=action, target_table=target_table, target_id=target_id, user_id=user_id,
                            role=role, q=q, since=since, limit=limit, offset=offset)
