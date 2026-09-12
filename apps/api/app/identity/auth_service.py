"""Console sign-in: password check, temporary lockout, refresh sessions, own profile.

Lockout: N wrong passwords in a row for the typed username (even an unknown one, so
answers never reveal which accounts exist) lock it for M minutes. The counter lives in
`login_attempts` (survives restarts, shared by API processes) and uses the PostgreSQL
clock; failures further apart than M minutes start a new count. Refresh tokens are
single use and capped by the absolute session length counted from the sign-in.
"""
import hashlib
import secrets
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.config import settings
from app.core.errors import BadRequest, Conflict, Invalid, TooManyAttempts, Unauthorized
from app.core.security import (create_access_token, create_refresh_token, decode_token, hash_password,
                               session_deadline, verify_password)
from app.db.models import RefreshSession, User
from app.identity.roles import ROLE_HOME, ROLE_LABEL, role_key
from app.identity.schemas import AVATAR_RE

# Verified even for unknown usernames so timing does not reveal which accounts exist.
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


def login_key(username: str) -> str:
    return username.strip().lower()[:255]


def _ensure_not_locked(db: Session, key: str) -> None:
    remaining = db.scalar(text(
        "SELECT EXTRACT(EPOCH FROM locked_until - now()) FROM login_attempts "
        "WHERE username_key = :k AND locked_until > now()"), {"k": key})
    if remaining:
        minutes = max(1, int((float(remaining) + 59) // 60))
        raise TooManyAttempts(
            f"Tài khoản tạm khoá do nhập sai mật khẩu nhiều lần. Vui lòng thử lại sau {minutes} phút.")


def _record_failure(db: Session, key: str) -> int:
    """Ghi một lần sai (commit ngay); trả về số lần thử còn lại (0 = vừa bị khoá)."""
    params = {"k": key, "window": settings.login_lockout_minutes}
    failures = db.scalar(text("""
        INSERT INTO login_attempts AS a (username_key, failures, last_failure_at)
        VALUES (:k, 1, now())
        ON CONFLICT (username_key) DO UPDATE SET
          failures = CASE WHEN a.locked_until IS NOT NULL
                            OR a.last_failure_at < now() - make_interval(mins => :window)
                          THEN 1 ELSE a.failures + 1 END,
          locked_until = NULL,
          last_failure_at = now()
        RETURNING failures"""), params)
    remaining = settings.login_max_failures - failures
    if remaining <= 0:
        db.execute(text("UPDATE login_attempts SET failures = 0, "
                        "locked_until = now() + make_interval(mins => :window) WHERE username_key = :k"), params)
        remaining = 0
    # Dọn tên đăng nhập sai đã cũ để bảng không phình vì các tên gõ bừa.
    db.execute(text("DELETE FROM login_attempts WHERE last_failure_at < now() - interval '1 day' "
                    "AND (locked_until IS NULL OR locked_until < now())"))
    db.commit()
    return remaining


def _clear_failures(db: Session, key: str) -> None:
    db.execute(text("DELETE FROM login_attempts WHERE username_key = :k"), {"k": key})


def _jti_hash(jti: str) -> str:
    return hashlib.sha256(jti.encode()).hexdigest()


def _open_session(db: Session, user: User, auth_time: datetime | None = None) -> str:
    """Store a new refresh session (only the hashed jti) and return the refresh token."""
    token, jti = create_refresh_token(str(user.user_id), auth_time=auth_time)
    expires_at = datetime.fromtimestamp(decode_token(token)['exp'], timezone.utc)
    db.add(RefreshSession(user_id=user.user_id, jti_hash=_jti_hash(jti), expires_at=expires_at))
    return token


def public_identity(user: User) -> dict:
    return {
        "user_id": str(user.user_id),
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "role_key": role_key(user.role),
        "role_label": ROLE_LABEL.get(user.role, user.role),
        "home": ROLE_HOME.get(user.role, "dashboard"),
        "team": user.team,
        "last_login": user.last_login_at,
        "avatar_url": user.avatar_url,
    }


def login(db: Session, username: str, password: str) -> dict:
    key = login_key(username)
    _ensure_not_locked(db, key)
    user = db.query(User).filter(User.username == username).first()
    password_ok = verify_password(password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if not user or not password_ok:
        remaining = _record_failure(db, key)
        if remaining == 0:
            raise TooManyAttempts(f"Nhập sai mật khẩu {settings.login_max_failures} lần. "
                                  f"Tài khoản tạm khoá {settings.login_lockout_minutes} phút.")
        raise Unauthorized(f"Sai tên đăng nhập hoặc mật khẩu (còn {remaining} lần thử).")
    if not user.is_active:
        raise Unauthorized("Tài khoản đã bị vô hiệu hoá")
    _clear_failures(db, key)
    access = create_access_token(str(user.user_id), user.role)
    refresh = _open_session(db, user)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    return {"access_token": access, "refresh_token": refresh}


def refresh(db: Session, refresh_token: str) -> dict:
    data = decode_token(refresh_token)
    if not data or data.get("type") != "refresh":
        raise Unauthorized("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.")
    try:
        subject = UUID(data.get('sub', ''))
    except (ValueError, TypeError, AttributeError):
        raise Unauthorized('Refresh token không hợp lệ') from None
    session = db.query(RefreshSession).filter_by(jti_hash=_jti_hash(str(data.get('jti', ''))), revoked_at=None).first()
    user = db.get(User, subject)
    if not session:
        raise Unauthorized("Refresh token đã bị thu hồi")
    if not user or not user.is_active:
        raise Unauthorized("Người dùng không tồn tại hoặc đã bị vô hiệu hoá")

    now = datetime.now(timezone.utc)
    # Hạn phiên tuyệt đối tính từ lúc đăng nhập; token cũ (chưa có auth_time) dùng iat.
    auth_epoch = data.get('auth_time') or data.get('iat')
    auth_time = datetime.fromtimestamp(int(auth_epoch), timezone.utc) if auth_epoch else now
    if now >= session_deadline(auth_time):
        session.revoked_at = now
        db.commit()
        raise Unauthorized("Phiên làm việc đã quá thời hạn. Vui lòng đăng nhập lại.")

    access = create_access_token(str(user.user_id), user.role)
    session.revoked_at = now
    new_refresh = _open_session(db, user, auth_time=auth_time)
    db.commit()
    return {"access_token": access, "refresh_token": new_refresh}


def logout(db: Session, refresh_token: str) -> None:
    data = decode_token(refresh_token)
    if data and data.get('type') == 'refresh' and data.get('jti'):
        db.query(RefreshSession).filter_by(jti_hash=_jti_hash(data['jti']), revoked_at=None).update(
            {RefreshSession.revoked_at: datetime.now(timezone.utc)})
        db.commit()


def update_profile(db: Session, current_user: User, full_name: str, email: str) -> dict:
    """Họ tên / email do chính người dùng sửa; username, vai trò, trạng thái chỉ ADMIN đổi."""
    user = db.get(User, current_user.user_id, with_for_update=True)
    before = {"full_name": user.full_name, "email": user.email}
    user.full_name, user.email = full_name, email
    user.updated_at = datetime.now(timezone.utc)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflict("Email đã được dùng cho tài khoản khác") from None
    write_audit(db, user_id=user.user_id, action="UPDATE_PROFILE", target_table="users",
                target_id=str(user.user_id), before_value=before,
                after_value={"full_name": user.full_name, "email": user.email})
    db.commit()
    return public_identity(user)


def update_avatar(db: Session, current_user: User, avatar: str | None) -> dict:
    """Đặt hoặc xoá (avatar = null) ảnh đại diện của chính mình."""
    if avatar is not None and not AVATAR_RE.match(avatar):
        raise Invalid("Ảnh đại diện phải là ảnh PNG, JPEG hoặc WEBP")
    user = db.get(User, current_user.user_id, with_for_update=True)
    had_avatar = user.avatar_url is not None
    user.avatar_url = avatar
    user.updated_at = datetime.now(timezone.utc)
    write_audit(db, user_id=user.user_id, action="UPDATE_PROFILE", target_table="users",
                target_id=str(user.user_id), before_value={"avatar": had_avatar},
                after_value={"avatar": avatar is not None})
    db.commit()
    return public_identity(user)


def change_password(db: Session, current_user: User, current_password: str, new_password: str) -> None:
    """Xác minh mật khẩu hiện tại rồi thu hồi mọi refresh session để các phiên khác đăng nhập lại."""
    user = db.get(User, current_user.user_id, with_for_update=True)
    if not verify_password(current_password, user.password_hash):
        raise BadRequest("Mật khẩu hiện tại không đúng")
    if len(new_password.encode('utf-8')) > 72:
        raise Invalid('Mật khẩu tối đa 72 byte UTF-8 với bcrypt')
    if verify_password(new_password, user.password_hash):
        raise Invalid("Mật khẩu mới phải khác mật khẩu hiện tại")
    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(new_password)
    user.updated_at = now
    db.query(RefreshSession).filter_by(user_id=user.user_id, revoked_at=None).update(
        {RefreshSession.revoked_at: now})
    write_audit(db, user_id=user.user_id, action="CHANGE_PASSWORD", target_table="users",
                target_id=str(user.user_id))
    db.commit()
