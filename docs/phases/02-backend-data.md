# Giai đoạn 02 — Backend và dữ liệu

## Mục tiêu

Xây dựng mô hình dữ liệu, ingestion idempotent, rule engine có phiên bản và workflow điều tra có thể
kiểm toán.

## Đầu ra

- Alembic migration và SQLAlchemy model cho giao dịch, cảnh báo, hồ sơ, evidence, rule và audit.
- API giao dịch/sự kiện xác thực với validation, API key hash và idempotency key.
- Bộ quy tắc TM/FRD, context builder, risk scoring và snapshot bằng chứng.
- Alert/case lifecycle, watchlist, STR/SAR và PDF nội bộ.
- Outbox job trong PostgreSQL, retry/lease/dead-letter và redrive có kiểm soát.

## Điều kiện hoàn tất

Migration khớp ORM; lỗi worker không để lại kết quả nghiệp vụ dở dang; một delivery lặp không tạo giao
dịch hay cảnh báo trùng. Các điều kiện này đang được unit/integration test bảo vệ.
