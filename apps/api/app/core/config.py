"""
Cấu hình ứng dụng — đọc toàn bộ secret từ biến môi trường (.env).
KHÔNG BAO GIỜ hard-code secret vào mã nguồn: DATABASE_URL và JWT_SECRET_KEY không có
giá trị mặc định, và ở APP_ENV=production API từ chối khởi động với khoá JWT yếu.
"""
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# apps/api — .env và đường dẫn tương đối neo vào đây thay vì thư mục đang chạy, để API,
# worker và các script trong database/ (chạy từ gốc repo) dùng cùng một cấu hình.
API_DIR = Path(__file__).resolve().parents[2]

# Giá trị mẫu trong các file .env.example: không bao giờ được dùng ở production.
PLACEHOLDER_SECRETS = frozenset({
    'CHANGE_ME_IN_PRODUCTION',
    'replace_with_random_secret',
    'doi-chuoi-nay-thanh-mot-chuoi-ngau-nhien-dai-it-nhat-32-ky-tu',
})


class Settings(BaseSettings):
    # --- Môi trường ---
    app_env: Literal['development', 'test', 'production'] = 'development'
    # Origin của console được gọi API từ trình duyệt (JSON list trong .env).
    cors_origins: list[str] = ['http://localhost:5173', 'http://127.0.0.1:5173',
                               'http://localhost:8000', 'http://127.0.0.1:8000']

    # --- CSDL ---
    database_url: str

    # --- Redis: hàng đợi giao dịch + sự kiện realtime ---
    redis_url: str = "redis://localhost:6379/0"
    queue_stream: str = 'tmfd:transactions'
    queue_group: str = 'tmfd-workers'
    queue_max_attempts: int = Field(5, ge=1, le=100)
    queue_retry_base_seconds: int = Field(5, ge=1)
    queue_retry_max_seconds: int = Field(300, ge=1)
    queue_visibility_seconds: int = Field(120, ge=10)
    # Kênh pub/sub cho sự kiện realtime (tách kênh khi chạy thêm một môi trường test).
    events_channel: str = 'tmfd:events'

    # --- Bảo mật: JWT và đăng nhập ---
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7  # legacy; phiên dùng refresh_token_expire_hours
    # Hạn TUYỆT ĐỐI của một phiên đăng nhập (tính từ lúc đăng nhập, làm mới token
    # không kéo dài) — mặc định 8 giờ, tương đương một ca làm việc.
    refresh_token_expire_hours: int = Field(8, ge=1, le=24 * 30)
    # Khoá đăng nhập tạm thời khi nhập sai mật khẩu liên tiếp.
    login_max_failures: int = Field(5, ge=1, le=100)
    login_lockout_minutes: int = Field(15, ge=1, le=24 * 60)

    # --- Tích hợp hệ thống nguồn (ingestion) ---
    ingestion_api_key_hash: str = ""  # lưu dạng băm, không lưu key thô
    # Khoá riêng cho simulator cục bộ. Giữ tách với integration key để demo
    # không làm gián đoạn nguồn giao dịch thật trên cùng môi trường phát triển.
    demo_ingestion_api_key_hash: str = ""

    # --- Nghiệp vụ và lưu trữ ---
    evidence_storage_dir: str = '../../.local/evidence'
    max_evidence_bytes: int = 10 * 1024 * 1024
    max_report_narrative_chars: int = 50000
    # Ngưỡng sinh cảnh báo mặc định (đọc từ CSDL ở production, đây là fallback)
    default_alert_threshold: float = 25.0

    model_config = SettingsConfigDict(env_file=API_DIR / ".env", env_file_encoding="utf-8")

    @field_validator('evidence_storage_dir')
    @classmethod
    def anchor_to_api_dir(cls, value):
        return str((API_DIR / value).resolve())

    @model_validator(mode='after')
    def refuse_weak_secrets(self):
        if not self.jwt_secret_key.strip():
            raise ValueError('JWT_SECRET_KEY chưa được đặt')
        if self.app_env == 'production' and (
                len(self.jwt_secret_key) < 32 or self.jwt_secret_key in PLACEHOLDER_SECRETS):
            raise ValueError('JWT_SECRET_KEY phải là chuỗi ngẫu nhiên từ 32 ký tự khi APP_ENV=production')
        return self


settings = Settings()
