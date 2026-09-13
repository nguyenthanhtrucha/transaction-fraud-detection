# Các giai đoạn thực hiện project

Các file trong thư mục này ghi lại mục tiêu, đầu ra và điều kiện hoàn tất của từng giai đoạn. Trạng thái
phản ánh repository tại ngày 13/09/2026.

| Giai đoạn | Trạng thái | Nội dung |
|---|---|---|
| [01 — Nền tảng](01-foundation.md) | Hoàn tất | Phạm vi, kiến trúc, cấu trúc repository |
| [02 — Backend và dữ liệu](02-backend-data.md) | Hoàn tất | Schema, ingestion, rule engine, workflow |
| [03 — Web và realtime](03-web-realtime.md) | Hoàn tất | React console, queue, WebSocket, simulator |
| [04 — Bảo mật và kiểm thử](04-security-verification.md) | Hoàn tất | Auth, RBAC, audit, test và CI |
| [05 — Sẵn sàng production](05-production-readiness.md) | Đang mở | HA, tải lớn, retention, quan sát vận hành |

Mỗi thay đổi lớn nên cập nhật file giai đoạn liên quan và biên bản `docs/VERIFICATION.md` nếu kết quả
kiểm thử thay đổi.
