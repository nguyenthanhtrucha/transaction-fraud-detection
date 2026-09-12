"""User administration (Administrator): accounts, roles, activation, login unlock."""
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.errors import Conflict, Invalid, NotFound
from app.core.security import hash_password
from app.db.models import LoginAttempt, User
from app.identity.auth_service import login_key
from app.identity.schemas import UserCreate, UserUpdate


def _iso(value):
    # Also stored in audit_logs (JSONB), which cannot hold datetime objects.
    return value.isoformat() if value is not None else None


def public_user(row: User, locked_until=None) -> dict:
    return {'user_id': str(row.user_id), 'username': row.username, 'email': row.email,
            'full_name': row.full_name, 'role': row.role, 'is_active': row.is_active,
            'team': row.team, 'last_login': _iso(row.last_login_at), 'login_locked_until': _iso(locked_until)}


def login_locks(db: Session, rows) -> dict:
    """username_key -> locked_until cho các tài khoản đang bị khoá đăng nhập."""
    keys = [login_key(r.username) for r in rows]
    if not keys:
        return {}
    return dict(db.execute(select(LoginAttempt.username_key, LoginAttempt.locked_until).where(
        LoginAttempt.username_key.in_(keys), LoginAttempt.locked_until > func.now())).all())


def list_users(db: Session, *, role=None, is_active=None, q=None, limit=50, offset=0) -> list[dict]:
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active.is_(is_active))
    if q:
        like = f"%{q}%"
        query = query.filter((User.username.ilike(like)) | (User.full_name.ilike(like)) | (User.email.ilike(like)))
    rows = query.order_by(User.username).offset(offset).limit(limit).all()
    locks = login_locks(db, rows)
    return [public_user(r, locks.get(login_key(r.username))) for r in rows]


def create_user(db: Session, payload: UserCreate, actor: User) -> dict:
    if len(payload.password.encode('utf-8')) > 72:
        raise Invalid('Mật khẩu tối đa 72 byte UTF-8 với bcrypt')
    row = User(**payload.model_dump(exclude={'password'}), password_hash=hash_password(payload.password))
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflict('Username hoặc email đã tồn tại') from None
    write_audit(db, user_id=actor.user_id, action='CREATE_USER', target_table='users',
                target_id=str(row.user_id), target_code=row.username, after_value=public_user(row))
    db.commit()
    return public_user(row)


def update_user(db: Session, user_id, payload: UserUpdate, actor: User) -> dict:
    row = db.get(User, user_id, with_for_update=True)
    if not row:
        raise NotFound('Không tìm thấy người dùng')
    if row.user_id == actor.user_id and (not payload.is_active or payload.role != 'ADMIN'):
        raise Conflict('Không tự vô hiệu hóa hoặc hạ quyền tài khoản quản trị đang sử dụng')
    before = public_user(row)
    row.role, row.is_active = payload.role, payload.is_active
    if 'team' in payload.model_fields_set:
        row.team = payload.team
    write_audit(db, user_id=actor.user_id, action='UPDATE_USER', target_table='users',
                target_id=str(row.user_id), target_code=row.username, before_value=before,
                after_value=public_user(row), reason=payload.reason)
    db.commit()
    return public_user(row, login_locks(db, [row]).get(login_key(row.username)))


def unlock_login(db: Session, user_id, reason: str, actor: User) -> dict:
    """Gỡ khoá đăng nhập tạm thời (sai mật khẩu nhiều lần) trước khi hết hạn."""
    row = db.get(User, user_id)
    if not row:
        raise NotFound('Không tìm thấy người dùng')
    key = login_key(row.username)
    locked_until = login_locks(db, [row]).get(key)
    if locked_until is None:
        raise Conflict('Tài khoản không bị khoá đăng nhập')
    db.execute(delete(LoginAttempt).where(LoginAttempt.username_key == key))
    write_audit(db, user_id=actor.user_id, action='UNLOCK_LOGIN', target_table='users',
                target_id=str(row.user_id), target_code=row.username,
                before_value={'login_locked_until': _iso(locked_until)},
                after_value={'login_locked_until': None}, reason=reason)
    db.commit()
    return public_user(row)
