# Mục lục tài liệu

Tài liệu trong repository chỉ giữ nội dung cần để hiểu, chạy, kiểm tra và bảo trì hệ thống. File xuất
Word/PDF, ảnh QA và script dựng báo cáo là artifact cục bộ, không phải tài liệu nguồn.

## Bắt đầu

- [Các giai đoạn thực hiện](phases/README.md)
- [Chạy realtime bằng Docker Compose](runbooks/realtime-docker.md)
- [Chạy realtime native trên Windows](runbooks/realtime-windows.md)
- [Xử lý sự cố realtime](runbooks/realtime-troubleshooting.md)
- [Quản lý secret](security/secrets.md)
- [Công nghệ và package cho máy mới](../tooling/README.md)

## Thiết kế và kiểm chứng

- [Kiến trúc Redis queue và realtime](architecture/realtime-queue.md)
- [Rule, API và STR/SAR](RULES_API_STR.md)
- [Biên bản kiểm tra gần nhất](VERIFICATION.md)

Tài liệu theo từng thành phần vẫn nằm cạnh mã nguồn: [API](../apps/api/README.md),
[web](../apps/web/README.md), [database](../database/README.md) và [tests](../tests/README.md).
