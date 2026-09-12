"""Who is calling and what they may do (authentication + role-based authorization).

Console users authenticate with a JWT access token, source systems (ingestion) with
an API key. Analyst, Compliance Officer and Admin are peer internal users: no role
inherits another's rights, so every endpoint lists its roles in require_roles(...).
Admin configures the system but never decides an investigation. Record-level rules
(alert assignee, case owner, maker-checker) live in the owning domain service.
"""
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_token, verify_api_key
from app.db.models import User
from app.db.session import get_db

bearer_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token không hợp lệ hoặc đã hết hạn")
    try:
        subject = UUID(payload.get('sub', ''))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(401, 'Token không hợp lệ') from None
    user = db.get(User, subject)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Người dùng không tồn tại hoặc đã bị vô hiệu hoá")
    return user


def require_roles(*allowed_roles: str):
    """Dependency factory: require_roles("ANALYST", "COMPLIANCE_OFFICER")."""
    allowed = frozenset(allowed_roles)

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Không đủ quyền thực hiện thao tác này")
        return current_user
    return checker


def verify_ingestion_api_key(x_api_key: str = Header(...)) -> None:
    """Source systems are machines: they authenticate with an API key, not a JWT."""
    accepted = (
        (settings.ingestion_api_key_hash and verify_api_key(x_api_key, settings.ingestion_api_key_hash))
        or (settings.demo_ingestion_api_key_hash and verify_api_key(x_api_key, settings.demo_ingestion_api_key_hash))
    )
    if not accepted:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API key không hợp lệ")
