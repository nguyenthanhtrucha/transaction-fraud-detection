# Quản lý secret

## Nguyên tắc

- `.env` chỉ tồn tại trên máy chạy và luôn bị Git ignore; repository chỉ giữ `.env.example`.
- Key ingestion thô thuộc hệ thống nguồn. API chỉ nhận giá trị SHA-256 qua biến môi trường.
- Mỗi môi trường dùng JWT secret, database password và ingestion key riêng; không dùng lại secret demo.
- Không đưa secret vào URL, ảnh chụp, log, báo cáo, issue, commit message hoặc lệnh CI in ra console.

## File cấu hình mẫu

| Môi trường | File mẫu | File thật bị ignore |
|---|---|---|
| Docker Compose | `.env.example` | `.env` |
| API/worker native | `apps/api/.env.example` | `apps/api/.env` |
| Web native | `apps/web/.env.example` | `apps/web/.env` |

Khi code đọc thêm biến môi trường, cập nhật file mẫu trong cùng pull request. Giá trị mẫu phải rỗng hoặc
rõ ràng không dùng được ở production.

## Rà soát

```powershell
.\scripts\check-repository-hygiene.ps1
git status --short --untracked-files=all
git check-ignore -v .env apps/api/.env apps/web/.env .local
```

Script chỉ báo đường dẫn và số dòng, không in nội dung khớp. Nó kiểm tra file đang được Git theo dõi;
secret scanner chuyên dụng vẫn nên được bật ở nền tảng Git trước khi triển khai production.

Nếu secret từng được commit: thu hồi/rotate ngay, xóa khỏi lịch sử Git bằng quy trình có review, rồi yêu
cầu tất cả clone cũ đồng bộ lại. Chỉ xóa file ở commit mới không làm secret biến mất khỏi lịch sử.
