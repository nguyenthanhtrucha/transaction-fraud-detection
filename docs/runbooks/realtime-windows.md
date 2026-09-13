# Chạy web realtime native trên Windows

Cách này thuận tiện khi phát triển API/web. PostgreSQL chạy native; Redis được lấy từ Docker Desktop nếu
cổng `127.0.0.1:56379` chưa có server tương thích.

## 1. Kiểm tra máy

```powershell
.\tooling\check-prerequisites.ps1 -Mode Native
.\scripts\setup_windows.ps1
Copy-Item apps\web\.env.example apps\web\.env -ErrorAction SilentlyContinue
```

Mở `apps/api/.env`, đặt `DATABASE_URL` cho PostgreSQL cục bộ. Script setup tự tạo JWT secret nếu file
chưa tồn tại. Không commit các file `.env`.

## 2. Khởi động đủ luồng realtime

```powershell
.\scripts\start-local.ps1
```

Script migration/seed database rỗng, chuẩn bị key simulator trong `.local/`, khởi động worker, API, Vite
và simulator. Địa chỉ native khác Docker:

- Web: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8001/docs
- API readiness: http://127.0.0.1:8001/health/ready
- Mật khẩu demo: `.local/demo-password.txt`

Để phát ngay một kịch bản cụ thể trong terminal riêng:

```powershell
.\scripts\start-simulator.ps1 -Scenario s04_funnel -ScenarioEvery 0
```

## 3. Dừng

```powershell
.\scripts\stop-local.ps1
```

Script chỉ dừng PID mà nó đã ghi trong `.local`; PostgreSQL và Redis container dùng chung vẫn được giữ.
