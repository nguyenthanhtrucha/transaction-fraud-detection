"""HTTP route for trusted-source authentication evidence (OTP failures, untrusted logins).

Stored in `auth_events` — source data from the digital channels, not an action of an
internal user, so it does not belong in `audit_logs`.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.identity.permissions import verify_ingestion_api_key
from app.transactions import service
from app.transactions.schemas import AuthEventIngest

router = APIRouter(prefix="/auth-events", tags=["authentication evidence"])


@router.post("", status_code=202, dependencies=[Depends(verify_ingestion_api_key)])
def ingest_auth_event(payload: AuthEventIngest, db: Session = Depends(get_db)):
    return service.ingest_auth_event(db, payload)
