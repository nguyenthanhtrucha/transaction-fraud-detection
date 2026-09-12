"""Request and response bodies of the sign-in, profile and user-administration API."""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Role = Literal['ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN']

# Ảnh đại diện được thu nhỏ phía trình duyệt (256px) trước khi gửi lên.
AVATAR_RE = re.compile(r'^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$')
MAX_AVATAR_CHARS = 400_000


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=255)
    email: str = Field(max_length=255, pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra='forbid')
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=72)


class AvatarUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    avatar: str | None = Field(default=None, max_length=MAX_AVATAR_CHARS)


class UserCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    # Quy ước: chữ thường, không dấu (vd. mainth = Nguyễn Thanh Mai), khớp CHECK trong CSDL.
    username: str = Field(min_length=3, max_length=64, pattern=r'^[a-z0-9_.-]+$')
    email: str = Field(max_length=255, pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    full_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=12, max_length=72)
    role: Role
    team: str | None = Field(default=None, max_length=128)

    @field_validator('username', 'email', mode='before')
    @classmethod
    def lower(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    role: Role
    is_active: bool
    reason: str = Field(min_length=5, max_length=2000)
    team: str | None = Field(default=None, max_length=128)


class UnlockLogin(BaseModel):
    model_config = ConfigDict(extra='forbid')
    reason: str = Field(min_length=5, max_length=2000)
