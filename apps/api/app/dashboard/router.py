"""HTTP route for the dashboard summary shared by the three console roles."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dashboard.queries import summary as dashboard_summary
from app.db.models import User
from app.db.session import get_db
from app.identity.permissions import require_roles

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(days: int = Query(14, ge=1, le=366), db: Session = Depends(get_db),
            _user: User = Depends(require_roles("ANALYST", "COMPLIANCE_OFFICER", "ADMIN"))):
    return dashboard_summary(db, days)
