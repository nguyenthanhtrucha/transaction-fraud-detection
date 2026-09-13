# Transaction Monitoring and Fraud Detection

Website giám sát giao dịch và phát hiện gian lận gần thời gian thực. Hệ thống tiếp nhận giao dịch qua
FastAPI, lưu dữ liệu và bằng chứng đánh giá trong PostgreSQL, xử lý hàng đợi bằng Redis Streams và cung
cấp giao diện nghiệp vụ bằng React.

## Chức năng chính

- Theo dõi giao dịch, sự kiện xác thực và cảnh báo theo thời gian thực.
- Chấm điểm rủi ro bằng bộ quy tắc có phiên bản và lưu bằng chứng giải thích.
- Quản lý cảnh báo, hồ sơ điều tra, tài liệu chứng minh và báo cáo STR/SAR nội bộ.
- Phân quyền cho Analyst, Compliance Officer và Administrator.
- Quản lý ngưỡng, watchlist, audit log và trạng thái hàng đợi.

## Công nghệ

- Backend: Python 3.12, FastAPI, SQLAlchemy và Alembic.
- Frontend: React, Vite và Chart.js.
- Dữ liệu: PostgreSQL 16+.
- Hàng đợi và realtime: Redis Streams, Redis Pub/Sub và WebSocket.
- Kiểm thử: Pytest và Vitest.

## Cấu trúc dự án

```text
transaction-fraud-detection/
├── .github/workflows/   quy trình kiểm tra liên tục
├── apps/
│   ├── api/             API, worker và công cụ quản trị
│   └── web/             website React
├── database/            migration, seed, generator và simulator
├── docs/                kiến trúc, bảo mật, giai đoạn và runbook
├── scripts/             thiết lập và vận hành cục bộ
├── tests/               unit, API, integration và smoke test
├── tooling/             yêu cầu công nghệ và kiểm tra máy mới
├── docker-compose.yml
└── .env.example
```

## Chạy bằng Docker Compose

```powershell
Copy-Item .env.example .env
# Thay toàn bộ giá trị mẫu bằng giá trị ngẫu nhiên dành riêng cho môi trường hiện tại.
docker compose up --build -d
```

- Website: http://127.0.0.1:5173
- API: http://127.0.0.1:8000
- Tài liệu API: http://127.0.0.1:8000/docs

Để nạp dữ liệu minh họa vào database rỗng, đặt `DEMO_USER_PASSWORD` trong `.env`, sau đó chạy:

```powershell
docker compose run --rm api python -m database.scripts.reset_demo_db --if-empty
```

## Chạy cục bộ trên Windows

Yêu cầu Python 3.12, Node.js, PostgreSQL và Redis hoặc Docker Desktop.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_windows.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\start-local.ps1
```

Script khởi động tự sinh mật khẩu cho tài khoản minh họa và lưu trong `.local/demo-password.txt`.
Thông tin này chỉ tồn tại trên máy phát triển và không được Git theo dõi.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest tests\unit -q
$env:REDIS_TEST_URL='redis://127.0.0.1:56379/15'
.\.venv\Scripts\python.exe -X utf8 tests\run_integration.py
Set-Location apps\web
npm test
npm run build
```

Integration test chỉ dùng database tạm `tmfd_rule_str_test`. Không chạy smoke test với database chứa dữ
liệu thật.

## Quản lý secret

- Không commit `.env`, khóa API thô, mật khẩu, private key, database dump, log hoặc evidence.
- Chỉ các file `.env.example` với giá trị mẫu được lưu trong repository.
- `JWT_SECRET_KEY`, `POSTGRES_PASSWORD` và khóa ingestion phải được tạo riêng cho từng môi trường.
- Hệ thống chỉ lưu SHA-256 của khóa ingestion; khóa thô được cấp một lần cho hệ thống nguồn.
- Nếu một secret từng bị commit, cần thu hồi secret đó và làm sạch toàn bộ lịch sử Git trước khi dùng lại.

## Phạm vi sử dụng

Dữ liệu minh họa được sinh tổng hợp và không chứa thông tin khách hàng thật. Các ngưỡng phát hiện phải
được hiệu chỉnh trước khi áp dụng cho dữ liệu vận hành. Website hỗ trợ quá trình rà soát của con người;
không tự kết luận hành vi vi phạm, phong tỏa tài khoản hoặc gửi báo cáo cho cơ quan quản lý.

Tài liệu chi tiết: [backend](apps/api/README.md), [frontend](apps/web/README.md),
[database](database/README.md), [kiểm thử](tests/README.md) và
[mục lục tài liệu](docs/README.md).

Để dựng trên máy khác, bắt đầu tại [tooling/README.md](tooling/README.md). Hai cách chạy realtime
được mô tả riêng cho [Docker Compose](docs/runbooks/realtime-docker.md) và
[Windows native](docs/runbooks/realtime-windows.md).
