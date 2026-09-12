"""Demo internal users (fictional Vietnamese staff). Idempotent upsert by username.

Username convention used by many Vietnamese companies: given name + initials of
family and middle names (Nguyễn Thanh Mai -> mainth). Emails use the non-routable
``tmfd.local`` domain. The password of newly created accounts comes from
DEMO_USER_PASSWORD (scripts/start-local.ps1 keeps one in .local/demo-password.txt);
it is never stored in the repository. Existing accounts keep their password.
"""
import os

from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from database.generators.vn_reference import STAFF


def seed_staff(db, password: str | None = None) -> dict[str, User]:
    users = {}
    password_hash = None
    for username, full_name, role, team in STAFF:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            if password_hash is None:
                password = password or os.environ.get('DEMO_USER_PASSWORD')
                if not password:
                    raise RuntimeError('Đặt DEMO_USER_PASSWORD (mật khẩu cho tài khoản demo mới) trước khi nạp dữ liệu demo')
                password_hash = hash_password(password)
            user = User(username=username, email=f'{username}@tmfd.local', full_name=full_name,
                        role=role, team=team, password_hash=password_hash)
            db.add(user)
        users[username] = user
    db.flush()
    return users
