# Backend — Transaction Monitoring and Fraud Detection

FastAPI application cho ingestion, transaction monitoring, alert/case workflow, STR/SAR và realtime queue.

## Cấu trúc

```text
apps/api/
├── app/
│   ├── core/          ID, security, cấu hình và regulatory constants
│   ├── db/            SQLAlchemy session/Base và ORM model
│   ├── identity/      authentication, user và authorization
│   ├── rules/         TM/FRD rule implementations và parameter validation
│   ├── transactions, alerts, cases, reports, watchlist/
│   ├── monitoring/    context, scoring, queue và pipeline
│   ├── realtime/      WebSocket event delivery
│   └── main.py        FastAPI entry point
├── cli/              công cụ vận hành user/API key/queue
└── requirements.txt
```

Migration, seed và generator nằm ở `../../database/`, cùng cấp với `apps/`. Schema chính thức hiện có một
baseline `0001_baseline`. Khi thay đổi schema sau khi baseline được phát hành, tạo revision mới; không sửa
lịch sử migration đã triển khai.

## Chạy

Từ thư mục gốc repository:

```powershell
.\.venv\Scripts\python.exe -m alembic -c database\alembic.ini upgrade head
Set-Location apps\api
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
..\..\.venv\Scripts\python.exe -m app.worker
```

Tạo người dùng hoặc API key:

```powershell
..\..\.venv\Scripts\python.exe cli\create_user.py --username admin --email admin@example.com --role ADMIN --password '<PASSWORD>'
..\..\.venv\Scripts\python.exe cli\create_user.py --api-key
```

## Database và demo

Xem [../../database/README.md](../../database/README.md) để biết schema, ID, loại dữ liệu, threshold, scenario và
quy trình reset. Lệnh reset có backup, chỉ chấp nhận database demo được cho phép và chạy từ thư mục gốc repo:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m database.scripts.reset_demo_db --yes
```

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest tests\unit -q
.\.venv\Scripts\python.exe -X utf8 tests\run_integration.py
```

Integration runner dùng database riêng `tmfd_rule_str_test`. Không trỏ test hoặc API smoke vào database
demo/production. Chi tiết ở [../../tests/README.md](../../tests/README.md).

## Nguyên tắc runtime

- Giao dịch/auth event từ hệ thống nguồn xác thực bằng API key; người dùng console dùng JWT.
- Ingestion idempotent; transaction source fields được bảo vệ khỏi sửa/xóa sau khi nhận.
- PostgreSQL là source-of-truth. Redis là transport queue/event và có thể phục hồi từ outbox job.
- Context Builder chụp rule version; risk score và matched signals có thể tái giải thích.
- Business code hiển thị cho người dùng; UUIDv7 dùng cho quan hệ/API.
- Cờ báo cáo pháp lý không tự cộng điểm hoặc tạo alert.
