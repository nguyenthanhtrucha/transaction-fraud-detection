# Chạy web realtime bằng Docker Compose

Đây là cách gọn nhất trên máy mới. Chỉ cần Docker Desktop có Compose; Python/Node/PostgreSQL/Redis chạy
trong container.

## 1. Chuẩn bị secret cục bộ

```powershell
Copy-Item .env.example .env
```

Tạo giá trị ngẫu nhiên riêng cho `POSTGRES_PASSWORD`, `JWT_SECRET_KEY`, `DEMO_USER_PASSWORD` và key
ingestion. Điền key demo thô vào `DEMO_INGESTION_API_KEY`, SHA-256 của chính key đó vào
`DEMO_INGESTION_API_KEY_HASH`; điền hash của key nguồn thật vào `INGESTION_API_KEY_HASH`. Không commit
`.env`. Có thể tạo cặp key/hash bằng CLI sau khi image được build:

```powershell
docker compose build api
docker compose run --rm api python cli/create_user.py --api-key
```

CLI in key đúng một lần; lưu key thô ở secret store hoặc chỉ trong `.env` demo.

## 2. Khởi động và nạp demo

```powershell
docker compose up --build -d
docker compose run --rm api python -m database.scripts.reset_demo_db --if-empty
docker compose --profile demo up -d simulator
docker compose ps
```

- Web: http://127.0.0.1:5173
- API docs: http://127.0.0.1:8000/docs
- API readiness: http://127.0.0.1:8000/health/ready

Simulator gửi một giao dịch thường mỗi 4,2 giây và chèn kịch bản định kỳ. Worker đọc Redis Stream, ghi
kết quả vào PostgreSQL rồi phát event; web nhận event qua `/ws/alerts`.

## 3. Quan sát và dừng

```powershell
docker compose logs -f simulator worker api
docker compose stop simulator
docker compose down
```

`docker compose down` không xóa volume. Chỉ dùng `down -v` khi người dùng chủ động muốn xóa toàn bộ dữ
liệu demo cục bộ.
