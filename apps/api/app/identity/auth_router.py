"""HTTP routes for console sign-in and the signed-in user's own profile."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import get_db
from app.identity import auth_service
from app.identity.permissions import get_current_user
from app.identity.schemas import AvatarUpdate, LoginRequest, PasswordChange, ProfileUpdate, RefreshRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return auth_service.login(db, payload.username, payload.password)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh(db, payload.refresh_token)


@router.post('/logout')
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    auth_service.logout(db, payload.refresh_token)
    return {'status': 'ok'}


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    """Identity + canonical role/role_key for the console to bootstrap its shell."""
    return auth_service.public_identity(current_user)


@router.patch("/me")
def update_me(payload: ProfileUpdate, db: Session = Depends(get_db),
              current_user: User = Depends(get_current_user)):
    return auth_service.update_profile(db, current_user, payload.full_name, payload.email)


@router.put("/me/avatar")
def update_avatar(payload: AvatarUpdate, db: Session = Depends(get_db),
                  current_user: User = Depends(get_current_user)):
    return auth_service.update_avatar(db, current_user, payload.avatar)


@router.post("/change-password")
def change_password(payload: PasswordChange, db: Session = Depends(get_db),
                    current_user: User = Depends(get_current_user)):
    auth_service.change_password(db, current_user, payload.current_password, payload.new_password)
    return {"status": "ok"}
