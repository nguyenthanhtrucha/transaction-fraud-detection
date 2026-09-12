"""
Bảo mật cốt lõi: băm mật khẩu, JWT access/refresh token, so sánh API key
chống tấn công thời gian (timing attack).
"""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


# ---------------------------------------------------------------------------
# Mật khẩu người dùng
# ---------------------------------------------------------------------------
def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


# ---------------------------------------------------------------------------
# JWT — access token ngắn (15 phút) + refresh token có hạn TUYỆT ĐỐI tính từ lúc
# đăng nhập (mặc định 8 giờ). `auth_time` đi theo mọi lần làm mới, nên xoay vòng
# refresh token không kéo dài được phiên quá thời hạn đó.
# ---------------------------------------------------------------------------
def create_access_token(user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def session_deadline(auth_time: datetime) -> datetime:
    """Thời điểm phiên đăng nhập bắt đầu lúc `auth_time` phải kết thúc."""
    return auth_time + timedelta(hours=settings.refresh_token_expire_hours)


def create_refresh_token(user_id: str, auth_time: datetime | None = None) -> tuple[str, str]:
    """Trả về (token, jti). jti được băm và lưu trong refresh_sessions để thu hồi.
    `auth_time` = lúc đăng nhập (mặc định: bây giờ); hạn token = auth_time + N giờ."""
    now = datetime.now(timezone.utc)
    auth_time = auth_time or now
    jti = str(uuid.uuid4())
    payload = {
        "sub": user_id,
        "type": "refresh",
        "iat": now,
        "exp": session_deadline(auth_time),
        "auth_time": int(auth_time.timestamp()),
        "jti": jti,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, jti


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None


# ---------------------------------------------------------------------------
# API key cho nguồn giao dịch (Ingestion) — không phải người nên không dùng JWT
# ---------------------------------------------------------------------------
def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def verify_api_key(raw_key: str, expected_hash: str) -> bool:
    """So sánh chống timing attack bằng hmac.compare_digest thay vì '=='."""
    return hmac.compare_digest(hash_api_key(raw_key), expected_hash)


def generate_api_key() -> str:
    return secrets.token_urlsafe(32)
