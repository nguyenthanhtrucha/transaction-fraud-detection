"""HTTP routes: transaction ingestion (source systems, API key) and lookup (console)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.identity.permissions import require_roles, verify_ingestion_api_key
from app.transactions import queries, service
from app.transactions.schemas import TransactionAccepted, TransactionIngest

router = APIRouter(tags=["transactions"])
CONSOLE_ROLES = ("ANALYST", "COMPLIANCE_OFFICER", "ADMIN")


@router.get("/transactions")
def list_transactions(
    q: str | None = Query(default=None, max_length=128),
    status_filter: str | None = Query(default=None, alias="status"),
    window: str | None = Query(default=None, description="24h | 7d | 30d | 90d | all"),
    flagged: bool | None = None,
    min_score: float | None = Query(default=None, ge=0, le=100),
    regulatory: bool | None = Query(default=None, description="Chỉ giao dịch thuộc diện báo cáo pháp lý"),
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _user=Depends(require_roles(*CONSOLE_ROLES)),
):
    return queries.list_transactions(db, q=q, status=status_filter, window=window, flagged=flagged,
                                     min_score=min_score, regulatory=regulatory, limit=limit, offset=offset)


@router.get("/transactions/{transaction_id}")
def get_transaction(transaction_id: UUID, db: Session = Depends(get_db),
                    _user=Depends(require_roles(*CONSOLE_ROLES))):
    return queries.transaction_detail(db, transaction_id)


@router.post("/transactions", response_model=TransactionAccepted, status_code=status.HTTP_202_ACCEPTED,
             dependencies=[Depends(verify_ingestion_api_key)])
def ingest_transaction(payload: TransactionIngest, db: Session = Depends(get_db)):
    return service.ingest_transaction(db, payload)
