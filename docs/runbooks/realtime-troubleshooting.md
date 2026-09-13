# Xử lý sự cố realtime

## Web chạy nhưng không có cập nhật mới

1. Kiểm tra API readiness và đăng nhập lại để có access token mới.
2. Kiểm tra worker/simulator đang chạy: `docker compose ps` hoặc các PID trong `.local/`.
3. Xem log: `docker compose logs worker simulator api` hoặc `.local/*-error.log`.
4. Kiểm tra Redis và queue qua `GET /queue/status` bằng tài khoản ADMIN.

## WebSocket đóng liên tục

- Mã `4401`: token hết hạn/không hợp lệ hoặc user bị vô hiệu hóa; đăng nhập lại.
- Mã `1011`: API không subscribe được Redis; kiểm tra `REDIS_URL` và health Redis.
- Sai origin/port: Docker dùng API `8000`, native dùng API `8001`; kiểm tra `VITE_API_BASE_URL` và
  `VITE_WS_BASE_URL`.

Client tự reconnect với backoff tối đa 30 giây. Không cần reload liên tục khi Redis vừa phục hồi.

## Giao dịch vào nhưng không được chấm điểm

- `POST /transactions` trả `202` chỉ xác nhận PostgreSQL đã nhận giao dịch/job.
- Kiểm tra job ở READY/QUEUED/RUNNING/DEAD bằng queue API.
- Khởi động lại worker; lease sẽ phục hồi job RUNNING hết hạn.
- Job DEAD chỉ redrive sau khi đọc lỗi và dùng đúng `expected_generation`; thao tác được audit.

## Không seed được demo

Đợi PostgreSQL/migration healthy rồi chạy lại `reset_demo_db --if-empty`. Lệnh không xóa database có dữ
liệu. Không dùng `reset_demo_db` hoặc simulator với connection string production.
