"""HTTP routes for the watchlist: read for every console role, changes for ADMIN (audited)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import get_db
from app.identity.permissions import require_roles
from app.watchlist import service
from app.watchlist.schemas import EntityType, WatchlistCreate, WatchlistUpdate

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("")
def list_watchlist(
    entity_type: EntityType | None = None,
    is_active: bool | None = None,
    q: str | None = Query(default=None, max_length=255),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("ANALYST", "COMPLIANCE_OFFICER", "ADMIN")),
):
    return service.list_entries(db, entity_type=entity_type, is_active=is_active, q=q, limit=limit, offset=offset)


@router.post("", status_code=201)
def create_watchlist(payload: WatchlistCreate, db: Session = Depends(get_db),
                     user: User = Depends(require_roles("ADMIN"))):
    return service.create_entry(db, payload, user)


@router.patch("/{watchlist_id}")
def update_watchlist(watchlist_id: UUID, payload: WatchlistUpdate, db: Session = Depends(get_db),
                     user: User = Depends(require_roles("ADMIN"))):
    return service.update_entry(db, watchlist_id, payload, user)


@router.delete("/{watchlist_id}")
def deactivate_watchlist(watchlist_id: UUID, reason: str = Query(min_length=5, max_length=2000),
                         db: Session = Depends(get_db), user: User = Depends(require_roles("ADMIN"))):
    return service.deactivate_entry(db, watchlist_id, reason, user)
