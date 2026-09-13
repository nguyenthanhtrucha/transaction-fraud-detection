# Giai đoạn 04 — Bảo mật và kiểm thử

## Mục tiêu

Đóng các ranh giới xác thực/phân quyền, ngăn secret đi vào Git và tạo bộ kiểm tra tái lập.

## Đầu ra

- JWT access token, session expiry/lockout, API key hash, RBAC và audit log.
- Validation file evidence, SHA-256, giới hạn kích thước và snapshot báo cáo.
- Unit, API, integration, smoke và frontend tests; CI dùng PostgreSQL/Redis tạm.
- `.env.example` đầy đủ, `.gitignore` cho runtime artifact và script kiểm tra repository hygiene.

## Điều kiện hoàn tất

Không có file secret thật được Git theo dõi; test/build chuẩn vượt qua; mọi credential demo chỉ tồn tại ở
`.env` hoặc `.local/` bị ignore. Kết quả gần nhất được ghi trong `docs/VERIFICATION.md`.
