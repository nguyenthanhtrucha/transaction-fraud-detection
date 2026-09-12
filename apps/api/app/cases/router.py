"""HTTP routes for the case list, the investigation workspace and case transitions."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.cases import queries, service
from app.cases.schemas import CaseTransition
from app.db.models import User
from app.db.session import get_db
from app.identity.permissions import require_roles

router = APIRouter(prefix="/cases", tags=["cases"])
CONSOLE_ROLES = ('ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN')


@router.get('')
def list_cases(
    alert_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    owned_by: UUID | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user=Depends(require_roles(*CONSOLE_ROLES)),
):
    return queries.list_cases(db, alert_id=alert_id, status=status_filter, owned_by=owned_by,
                              limit=limit, offset=offset)


@router.get('/{case_id}')
def get_case(case_id: UUID, db: Session = Depends(get_db), user=Depends(require_roles(*CONSOLE_ROLES))):
    return queries.case_detail(db, case_id)


@router.post("/{case_id}/transition")
def update_case(case_id: UUID, payload: CaseTransition, db: Session = Depends(get_db),
                user: User = Depends(require_roles("ANALYST", "COMPLIANCE_OFFICER"))):
    return service.transition_case(db, case_id, payload.status, payload.conclusion, user)
