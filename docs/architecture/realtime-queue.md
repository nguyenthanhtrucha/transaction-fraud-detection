# Redis queue và vận hành

## Luồng xử lý

1. POST `/transactions` ghi giao dịch PENDING và job READY trong cùng transaction PostgreSQL. Commit thành công mới trả 202. Redis tạm ngắt không làm mất job đã tiếp nhận.
2. Worker có dispatcher quét job đến hạn, dùng `FOR UPDATE SKIP LOCKED`, gửi ID/generation vào Redis Streams và đánh dấu QUEUED. Crash giữa publish và commit có thể tạo delivery trùng, không tạo thêm giao dịch.
3. Consumer group nhận job. Worker khóa job, tăng attempts và ghi RUNNING/lease trước khi đánh giá; lượt bị ngắt cũng được tính.
4. Đánh giá rule, ghi điểm/cảnh báo/bằng chứng và chuyển job DONE trong cùng transaction. Chỉ sau commit mới XACK. Row lock, generation và trạng thái terminal ngăn ghi nghiệp vụ trùng.
5. Đánh giá thất bại rollback toàn bộ thay đổi nghiệp vụ qua savepoint, tăng generation và hẹn READY. Backoff mặc định 5, 10, 20, 40 giây, tối đa 300 giây; tối đa 5 lượt bao gồm lượt đầu. Các giá trị lấy từ môi trường.
6. Hết lượt thì chuyển DEAD trong PostgreSQL, đồng thời dispatcher gửi ID vào stream DLQ. Nếu Redis lỗi, trạng thái DEAD vẫn xem được qua API; gửi DLQ được thử lại khi kết nối phục hồi.
7. RUNNING hết lease được phục hồi với generation mới; hết lượt thì DEAD. Khi evaluation còn giữ khóa DB, dispatcher bỏ qua job đó. XAUTOCLAIM phục hồi message pending; PostgreSQL republish job quá hạn để còn phục hồi khi mất cả Redis stream.

Đây là giao nhận **ít nhất một lần**, kết hợp ghi nghiệp vụ idempotent; không tuyên bố hệ thống phân tán exactly-once. Worker chạy các job tuần tự trong mỗi tiến trình; có thể chạy nhiều tiến trình nhờ consumer group và khóa PostgreSQL. Không dùng Redis Pub/Sub làm hàng đợi bền vững.

## Cấu hình

Trong `apps/api/.env` (Docker đặt các biến tương đương ở environment của API/worker):

```dotenv
REDIS_URL=redis://127.0.0.1:56379/0
QUEUE_STREAM=tmfd:transactions
QUEUE_GROUP=tmfd-workers
QUEUE_MAX_ATTEMPTS=5
QUEUE_RETRY_BASE_SECONDS=5
QUEUE_RETRY_MAX_SECONDS=300
QUEUE_VISIBILITY_SECONDS=120
```

Redis cần hỗ trợ Streams và XAUTOCLAIM (Redis 6.2+). Docker dùng Redis 7.4, AOF/everysec, volume riêng và noeviction. DB và Redis không publish port ra host trong Compose. Backend/frontend bind loopback. Redis dùng noeviction nghĩa là khi thiếu RAM, publish có thể thất bại; outbox PostgreSQL giữ job để gửi lại, không bỏ job cũ.

Trên máy hiện tại: Memurai Developer 4.2.3 được tải qua endpoint Download chính thức, chữ ký Authenticode hợp lệ, giải nén vào `.local/memurai/`. Chạy ở loopback 56379 với dữ liệu AOF trong `.local/redis-data/`. Không cài Windows service hoặc thay đổi firewall. Đây là server tương thích Redis trên Windows, không phải Docker Redis. Bản Developer tự dừng sau 10 ngày và không dùng cho production. Bản ZIP không chứa bộ chạy này; máy mới lấy tại https://www.memurai.com/get-memurai hoặc dùng Docker Compose.

Nguồn: [Redis Streams](https://redis.io/docs/latest/develop/data-types/streams/), [XAUTOCLAIM](https://redis.io/docs/latest/commands/xautoclaim/), [Redis trên Windows qua Memurai](https://redis.io/tutorials/howtos/how-to-run-redis-on-windows-natively-with-memurai/).

## API và giao diện

ADMIN được dùng:

- GET `/queue/status`: Redis kết nối hay không, heartbeat worker trong 300 giây, số job theo READY/QUEUED/RUNNING/DONE/DEAD.
- GET `/queue/jobs?status=DEAD&limit=50&offset=0`: có kiểm tra bộ lọc và phân trang.
- POST `/queue/jobs/{transaction_id}/redrive`: body `expected_generation` và `reason`. Chỉ nhận job DEAD đúng generation, reset lượt, tăng generation và ghi audit cùng transaction. Trả 409 nếu job đã được chạy lại hoặc thay đổi.

Trang React **Hàng đợi** hỗ trợ xem trạng thái và chạy lại 50 job DLQ gần nhất. Các trang tiếp theo có thể lấy qua API. Thông tin lỗi lưu tên lớp exception, không lưu nội dung exception có thể chứa dữ liệu khách hàng. Khi redrive, rule được đánh giá theo cấu hình hiện hành; giao dịch đã terminal không bị chấm lại.

`/health` là liveness của API. `/health/ready` kiểm tra PostgreSQL/schema queue và Redis, trả 503 khi dependency lỗi; không coi đây là chứng nhận worker còn sống. Heartbeat tại `/queue/status` là tín hiệu gần đây, không phải cam kết worker xử lý xong trong 300 giây.

## Chạy và phục hồi

Từ gốc dự án: `scripts/start-local.ps1` kiểm tra PostgreSQL, khởi động Redis Docker khi cần, chạy migration, rồi khởi động worker/API/frontend. `scripts/start-worker.ps1` có kiểm tra PID để tránh mở worker trùng. Từ `apps/api` có thể chạy trực tiếp `python -m app.worker`.

Job demo PENDING được nạp trước khi triển khai Redis không tự bị đẩy hàng loạt vào queue. Để xem 100 job thiếu outbox: từ `apps/api` chạy `python cli/backfill_queue.py --limit 100`. Thêm `--enqueue` mới ghi job. Công cụ chỉ chọn PENDING thiếu job, không sửa lại giao dịch đã chấm.

Khi Redis hoặc PostgreSQL ngắt: worker reconnect, không ACK trước khi lưu kết quả. Khi worker bị ngắt: khởi động lại và chờ visibility timeout để job RUNNING được phục hồi. Nếu mất Redis volume, các job READY/QUEUED/RUNNING được republish; DLQ PostgreSQL vẫn là nguồn quản trị chính. Những job DEAD đã từng gửi không tự tái tạo toàn bộ lịch sử stream DLQ sau khi mất Redis; API vẫn giữ đủ trạng thái để redrive.

DONE và DEAD trong PostgreSQL chưa có chính sách tự xóa. Stream đã xử lý được XACK/XDEL; stream DLQ và invalid cần chính sách lưu trữ vận hành trước production. Không tự trim stream đang pending. Kết quả benchmark tải lớn, HA/Redis Cluster và kiểm thử Docker còn chưa có.

ACK và xóa message được gửi trong cùng Redis MULTI/EXEC để tránh message đã ACK còn tồn tại nếu kết nối ngắt giữa hai bước. Khi sửa mã worker, dùng `scripts/restart-worker.ps1` (hoặc VS Code task Restart worker); script kiểm tra PID thuộc dự án trước khi dừng. Job đang chạy sẽ được phục hồi qua lease. Lệnh start-local chờ readiness API/Redis/PostgreSQL và HTTP frontend trước khi báo thành công.
