"""HTTP routes for the alert queue, alert detail and triage actions."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.alerts import queries, service
from app.alerts.schemas import DismissRequest
from app.db.models import User
from app.db.session import get_db
from app.identity.permissions import require_roles

router = APIRouter(prefix="/alerts", tags=["alerts"])
CONSOLE_ROLES = ("ANALYST", "COMPLIANCE_OFFICER", "ADMIN")


@router.get("")
def list_alerts(
    status_filter: str | None = Query(None, description="Một hoặc nhiều trạng thái, phân tách bằng dấu phẩy"),
    severity: Literal['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'] | None = None,
    assigned_to: UUID | None = None,
    unassigned: bool | None = None,
    q: str | None = Query(None, max_length=100),
    envelope: bool = False,
    limit: int = Query(200, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(*CONSOLE_ROLES)),
):
    return queries.list_alerts(db, status_filter=status_filter, severity=severity, assigned_to=assigned_to,
                               unassigned=unassigned, q=q, envelope=envelope, limit=limit, offset=offset)


@router.get("/{alert_id}")
def get_alert(alert_id: UUID, db: Session = Depends(get_db),
              _user: User = Depends(require_roles(*CONSOLE_ROLES))):
    return queries.alert_detail(db, alert_id)


@router.get("/{alert_id}/explanation")
def explain_alert(alert_id: UUID, db: Session = Depends(get_db),
                  _user: User = Depends(require_roles(*CONSOLE_ROLES))):
    return queries.explanation(db, alert_id)


# Claim → analyse → open case is Analyst work only.
@router.post("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_roles("ANALYST"))):
    return service.acknowledge(db, alert_id, user)


@router.post("/{alert_id}/dismiss")
def dismiss_alert(alert_id: UUID, payload: DismissRequest, db: Session = Depends(get_db),
                  user: User = Depends(require_roles("ANALYST"))):
    return service.dismiss(db, alert_id, payload.reason, user)


@router.post("/{alert_id}/case")
def open_case(alert_id: UUID, db: Session = Depends(get_db), user: User = Depends(require_roles("ANALYST"))):
    return service.open_case(db, alert_id, user)
