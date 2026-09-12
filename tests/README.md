# Kiểm thử — Transaction Monitoring and Fraud Detection

`pytest.ini` ở gốc repo khai báo `pythonpath` (`apps/api/` và gốc repo), nên toàn bộ lệnh Python
dưới đây được chạy trực tiếp từ **gốc repo**.

| Nhóm | Vị trí | Cần dịch vụ | Phạm vi |
|---|---|---|---|
| Unit | `tests/unit/` | Không | rule, risk scoring, vòng đời, hợp đồng ingestion, cấu hình, bảo mật lõi, lọc log, generator, kịch bản, simulator |
| Integration | `tests/integration/` | PostgreSQL (Redis tuỳ chọn) | context builder và rule trên dữ liệu thật, trigger/CHECK, STR/SAR, hàng đợi outbox/Redis |
| API | `tests/api/` | PostgreSQL | HTTP qua `TestClient`: xác thực, ma trận phân quyền, cảnh báo/vụ việc, watchlist, cấu hình, WebSocket, dashboard |
| Smoke | `tests/smoke/` | API + worker đang chạy | kịch bản HTTP đầu-cuối trên môi trường riêng |
| Frontend unit | `apps/web/src/**/*.test.js` | Không | quyền theo vai trò, điều hướng, hành động theo trạng thái, adapter, định dạng |

Dữ liệu dựng test dùng chung nằm ở `tests/support/factories.py`; fixture cơ sở dữ liệu ở `tests/conftest.py`.

## Unit

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest tests\unit -q
```

Test integration/API tự skip khi thiếu `TMFD_INTEGRATION=1`.

## Integration và API

```powershell
$env:REDIS_TEST_URL='redis://127.0.0.1:56379/15'
.\.venv\Scripts\python.exe -X utf8 tests\run_integration.py
```

Runner drop/create riêng database `tmfd_rule_str_test`, migrate từ rỗng, chạy `alembic check`, rồi chạy
`tests/integration` và `tests/api` với `TMFD_INTEGRATION=1`. Redis test dùng DB 15 và prefix ngẫu nhiên,
chỉ xoá key do chính test tạo; không `FLUSHDB`.

## API smoke

`tests/smoke/smoke_api.py` ghi dữ liệu. Chỉ chạy với API/worker riêng trỏ tới database `tmfd_feedback` và
Redis DB riêng; không chạy trên demo đang trình diễn hoặc production.

```powershell
$env:SMOKE_API_URL='http://127.0.0.1:8011'
.\.venv\Scripts\python.exe -X utf8 tests\smoke\smoke_api.py
```

Tài khoản mặc định: `mainth`, `khoavm`, `longhd`; có thể đổi bằng `SMOKE_ANALYST`, `SMOKE_COMPLIANCE`,
`SMOKE_ADMIN`.

## Database demo acceptance

```powershell
.\.venv\Scripts\python.exe -X utf8 -m database.scripts.reset_demo_db --yes
```

Lệnh chạy mọi transaction qua engine thật và ghi `.local/demo-scenarios.json`; thoát lỗi nếu scenario
không khớp rule kỳ vọng. Ground-truth label không nằm trong PostgreSQL.

## Frontend

```powershell
Set-Location apps\web
npm ci
npm test
npm run build
```

Unit test frontend chỉ kiểm phần logic thuần (không render component). Build không thay thế browser E2E.
