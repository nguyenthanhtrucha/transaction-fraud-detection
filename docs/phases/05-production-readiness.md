# Giai đoạn 05 — Sẵn sàng production

Giai đoạn này chưa hoàn tất. Không nên coi cấu hình demo hiện tại là cấu hình production.

## Công việc còn lại

- Benchmark tải ingestion/WebSocket và xác định SLO, capacity, timeout, pool size.
- Thiết kế PostgreSQL backup/restore, Redis HA/Cluster và diễn tập mất node/volume.
- Đặt retention cho job DONE/DEAD, stream DLQ, audit, báo cáo và evidence.
- Tích hợp secret manager, TLS/reverse proxy, rotation và quản lý khóa theo môi trường.
- Bổ sung metrics, distributed tracing, cảnh báo vận hành và runbook incident.
- Threat model, dependency/container scanning, pentest và rà soát quy định áp dụng.
- Thiết kế deploy/rollback nhiều môi trường và migration không downtime.

## Điều kiện hoàn tất dự kiến

Chỉ đóng giai đoạn khi có bằng chứng tải, phục hồi, bảo mật và vận hành; owner nghiệp vụ phê duyệt ngưỡng
rule; không còn credential/demo data mặc định trong môi trường production.
