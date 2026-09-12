"""HTTP routes for user administration (Administrator only)."""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.identity import users_service
from app.identity.permissions import require_roles
from app.identity.schemas import Role, UnlockLogin, UserCreate, UserUpdate

router = APIRouter(prefix='/users', tags=['users'])


@router.get('')
def list_users(role: Role | None = None, is_active: bool | None = None,
               q: str | None = Query(default=None, max_length=128),
               limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
               db: Session = Depends(get_db), user=Depends(require_roles('ADMIN'))):
    return users_service.list_users(db, role=role, is_active=is_active, q=q, limit=limit, offset=offset)


@router.post('', status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db), user=Depends(require_roles('ADMIN'))):
    return users_service.create_user(db, payload, user)


@router.patch('/{user_id}')
def update_user(user_id: UUID, payload: UserUpdate, db: Session = Depends(get_db),
                user=Depends(require_roles('ADMIN'))):
    return users_service.update_user(db, user_id, payload, user)


@router.post('/{user_id}/unlock-login')
def unlock_login(user_id: UUID, payload: UnlockLogin, db: Session = Depends(get_db),
                 user=Depends(require_roles('ADMIN'))):
    return users_service.unlock_login(db, user_id, payload.reason, user)
