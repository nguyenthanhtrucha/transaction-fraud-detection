# Giai đoạn 01 — Nền tảng và kiến trúc

## Mục tiêu

Xác định phạm vi hệ thống giám sát giao dịch, vai trò người dùng, luồng dữ liệu và ranh giới giữa API,
worker, web console, PostgreSQL và Redis.

## Đầu ra

- Monorepo tách `apps/api`, `apps/web`, `database`, `tests`, `docs` và `scripts`.
- FastAPI là cổng ingestion/nghiệp vụ; PostgreSQL là source of truth.
- Redis Streams vận chuyển job ít nhất một lần; Pub/Sub phát sự kiện WebSocket.
- Ba vai trò nghiệp vụ: Analyst, Compliance Officer và Administrator.
- Docker Compose và cấu hình mẫu không chứa secret thật.

## Điều kiện hoàn tất

Các thành phần có trách nhiệm rõ ràng, chạy được trong môi trường phát triển và không phụ thuộc dữ liệu
khách hàng thật. Giai đoạn này đã hoàn tất; thay đổi kiến trúc phải cập nhật `docs/architecture/`.
