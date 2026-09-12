"""HTTP routes for queue administration (Administrator only)."""
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.identity.permissions import require_roles
from app.monitoring import queue_service
from app.monitoring.schemas import Redrive

router = APIRouter(prefix='/queue', tags=['queue administration'])


@router.get('/status')
def queue_status(db: Session = Depends(get_db), user=Depends(require_roles('ADMIN'))):
    return queue_service.queue_status(db)


@router.get('/jobs')
def jobs(status: Literal['READY', 'QUEUED', 'RUNNING', 'DONE', 'DEAD'] = 'DEAD',
         limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
         db: Session = Depends(get_db), user=Depends(require_roles('ADMIN'))):
    return queue_service.list_jobs(db, status, limit, offset)


@router.post('/jobs/{transaction_id}/redrive')
def redrive(transaction_id: UUID, payload: Redrive, db: Session = Depends(get_db),
            user=Depends(require_roles('ADMIN'))):
    return queue_service.redrive_job(db, transaction_id, payload.expected_generation, payload.reason, user)
