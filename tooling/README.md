# Công nghệ và package cho máy mới

Thư mục này lưu **manifest yêu cầu và công cụ kiểm tra**, không lưu installer/binary. Package ứng dụng đã
được khóa trong `apps/api/requirements*.txt` và `apps/web/package-lock.json`.

## Lựa chọn A — Docker Compose (khuyến nghị để chạy website)

- Git 2.40+
- Docker Desktop/Engine có `docker compose`
- Khoảng 6 GB RAM trống và các cổng loopback 5173, 8000

Chạy `.\tooling\check-prerequisites.ps1 -Mode Docker`, sau đó làm theo
`docs/runbooks/realtime-docker.md`.

## Lựa chọn B — Native Windows (phát triển)

- Python 3.12 x64
- Node.js 20.19+ (khuyến nghị Node 22 LTS) và npm 10+
- PostgreSQL 16+
- Docker Desktop cho Redis 7.4, hoặc Redis-compatible server ở `127.0.0.1:56379`

```powershell
.\tooling\check-prerequisites.ps1 -Mode Native
.\scripts\setup_windows.ps1
Set-Location apps\web
npm ci
```

`versions.json` là inventory có thể đọc bằng máy. Không sao chép `.venv`, `node_modules`, database
volume hay `.local` sang máy khác; cài lại từ manifest để tránh binary sai hệ điều hành.
