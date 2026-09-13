# Giai đoạn 03 — Web console và realtime

## Mục tiêu

Cung cấp giao diện theo vai trò và phản ánh giao dịch/cảnh báo mới gần thời gian thực.

## Đầu ra

- React/Vite console cho dashboard, giao dịch, cảnh báo, hồ sơ, báo cáo, rule và quản trị.
- Client API tập trung, refresh session, route protection và RBAC ở giao diện.
- WebSocket `/ws/alerts` xác thực bằng access token, tự reconnect với exponential backoff.
- Redis Pub/Sub cho event; simulator gửi dữ liệu tổng hợp qua đúng ingestion API.
- Docker profile `demo` và script Windows để khởi động luồng realtime có thể tái lập.

## Điều kiện hoàn tất

Người dùng đăng nhập thấy cập nhật mới mà không reload; khi Redis ngắt, HTTP console vẫn dùng được và
WebSocket tự kết nối lại sau khi dịch vụ phục hồi. Hướng dẫn chạy nằm trong `docs/runbooks/`.
