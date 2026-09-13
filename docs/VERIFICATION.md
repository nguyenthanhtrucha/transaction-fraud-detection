# Biên bản kiểm tra — 13/09/2026

## Kết quả hiện tại

| Hạng mục | Kết quả |
|---|---|
| Unit test backend | **122 passed** |
| PostgreSQL integration và API | **126 passed**, 1 Redis protocol test được bỏ qua khi Redis không chạy |
| Alembic/ORM drift | **PASS** — không phát hiện migration mới ngoài lịch sử hiện hành |
| Frontend test | **35 passed** trong 7 test files |
| React production build | **PASS** — Vite xử lý 1.657 module |
| Repository hygiene | **PASS** — không có file cấm hoặc secret pattern độ tin cậy cao được track |
| Docker Compose | **PASS** — cấu hình thường và profile `demo` đều hợp lệ |
| PowerShell | **PASS** — script mới parse trên PowerShell 7 và chạy trên Windows PowerShell 5.1 |

Các cảnh báo còn lại đến từ API đã deprecated trong dependency `python-jose` và Starlette, không làm
thất bại kiểm thử.

## Phạm vi

- Migration PostgreSQL và tính nhất quán giữa schema với ORM.
- Quy tắc TM/FRD, context, risk score, snapshot phiên bản và watchlist.
- Ingestion validation, idempotency, xác thực, RBAC và audit log.
- Vòng đời cảnh báo, hồ sơ, evidence và báo cáo STR/SAR.
- Queue retry, dead-letter queue, redrive và cơ chế khôi phục outbox.
- API client, logic hiển thị, phân quyền giao diện và production bundle.

## Cách tái lập

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest tests\unit -q
.\.venv\Scripts\python.exe -X utf8 tests\run_integration.py
Set-Location apps\web
npm test
npm run build
```

Để chạy thêm kiểm tra Redis protocol thật, khởi động một Redis riêng cho test và đặt
`REDIS_TEST_URL`. Không dùng Redis hoặc database production cho bộ kiểm thử.

Không có `.env`, database dump, evidence, log hoặc dữ liệu runtime được Git theo dõi.
