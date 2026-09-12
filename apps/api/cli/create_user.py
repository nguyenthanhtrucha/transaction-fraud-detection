#!/usr/bin/env python3
"""
Tiện ích dòng lệnh:
  - Tạo user demo cho 3 vai trò (ANALYST / COMPLIANCE_OFFICER / ADMIN)
  - Sinh cặp API key cho ingestion (key thô để cấu hình client, key đã băm để dán vào .env)

Chạy từ thư mục apps/api/:
    python cli/create_user.py --username mainth --email mainth@tmfd.local --role ANALYST --password <mật-khẩu> --full-name "Nguyễn Thanh Mai"
    (tên đăng nhập: chữ thường, không dấu — tên + chữ cái đầu họ và tên đệm)
    python cli/create_user.py --api-key
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import generate_api_key, hash_api_key, hash_password
from app.db.session import SessionLocal
from app.db.models import User


def create_user(username: str, email: str, role: str, password: str, full_name: str):
    db = SessionLocal()
    try:
        user = User(
            username=username, email=email, role=role,
            password_hash=hash_password(password), full_name=full_name or username,
        )
        db.add(user)
        db.commit()
        print(f"Đã tạo user '{username}' vai trò {role}. user_id={user.user_id}")
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--username")
    parser.add_argument("--email")
    parser.add_argument("--role", choices=["ANALYST", "COMPLIANCE_OFFICER", "ADMIN"])
    parser.add_argument("--password")
    parser.add_argument("--full-name", default="")
    parser.add_argument("--api-key", action="store_true", help="Chỉ sinh cặp API key cho ingestion, không tạo user")
    args = parser.parse_args()

    if args.api_key:
        raw = generate_api_key()
        print(f"API key thô (đưa cho hệ thống nguồn giao dịch dùng, header x-api-key): {raw}")
        print(f"Giá trị đã băm (dán vào INGESTION_API_KEY_HASH trong .env):          {hash_api_key(raw)}")
        return

    if not all([args.username, args.email, args.role, args.password]):
        parser.error("Cần --username --email --role --password (hoặc dùng --api-key)")

    create_user(args.username, args.email, args.role, args.password, args.full_name)


if __name__ == "__main__":
    main()
