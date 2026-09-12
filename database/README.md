# Database — Transaction Monitoring and Fraud Detection

Tài liệu này mô tả PostgreSQL, migration, seed và bộ sinh dữ liệu của hệ thống giám sát giao dịch và
phát hiện gian lận. Đây không phải core banking hay sổ cái; hệ thống không lưu số dư và hiện chỉ tiếp
nhận giao dịch giữa các tài khoản đã biết trong cùng mô hình tổ chức.

## 1. Cấu trúc hiện tại

```text
database/
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 0001_baseline.py
│       └── 0001_baseline.sql
├── seeds/
│   ├── staff.py
│   ├── watchlist.py
│   └── demo_workflow.py
├── generators/
│   ├── vn_reference.py
│   ├── model.py
│   ├── population.py
│   ├── behavior.py
│   ├── scenarios.py
│   └── history.py
├── simulator/
│   └── live_stream.py
└── scripts/
    └── reset_demo_db.py
```

`database/` là component hạ tầng cấp cao, cùng cấp với `apps/`. Alembic dùng trực tiếp
`database/alembic.ini`; seed, generator và simulator dùng cấu hình, ORM (`apps/api/app/db/models.py`)
và service của API. DDL migration là nguồn schema chính thức.

## 2. Mô hình dữ liệu

Luồng chính:

```text
Customer ──< Account ──< Transaction >── Account
    │              │             │
    │              └── Device    ├──< TransactionRuleMatch >── RuleVersion >── Rule
    │                            ├── TransactionJob
    │                            └── Alert >── Case ──< Evidence
    │                                             ├──< CaseActivity
    │                                             └──< StrSarReport
    └── Province

User ──< Alert/Case/Evidence/Report/AuditLog
Account ──< AuthEvent
```

Baseline có 22 bảng. Các enum nghiệp vụ dùng `CHECK`, timestamp dùng `TIMESTAMPTZ`, tiền dùng
`NUMERIC(18,2)`, IP dùng `INET`, cấu hình/snapshot dùng `JSONB`. Giao dịch, rule version, rule match,
auth event, evidence, case activity và audit log được bảo vệ theo hướng append-only phù hợp từng entity.

Các index quan trọng bao phủ:

- lịch sử giao dịch theo tài khoản nguồn, tài khoản nhận, thiết bị và thời gian;
- backlog `PENDING/PROCESSING`, giao dịch `FLAGGED` và cờ báo cáo pháp lý;
- alert theo trạng thái, mức độ, assignee và case;
- case theo khách hàng, người mở và trạng thái;
- rule match, auth event, audit log và evidence theo khóa truy vấn chính;
- tìm tên khách hàng bằng PostgreSQL `pg_trgm`.

Với tải production lớn hơn, bước tiếp theo là benchmark trên dữ liệu đại diện rồi cân nhắc partition
`transactions` theo tháng. Không partition chỉ dựa trên số bản ghi demo.

## 3. Quy chuẩn định danh

| Entity | Khóa nội bộ | Mã nghiệp vụ / định danh nguồn |
|---|---|---|
| User | UUIDv7 | `username`, duy nhất |
| Customer | UUIDv7 | `CUS-00000001`, DB trigger sinh |
| Account | UUIDv7 | BANK/CARD: 12 số có Luhn; EWALLET: số điện thoại 10 số |
| Transaction | UUIDv7 | `TXN-YYMMDD-000000001`, DB trigger sinh theo ngày giao dịch |
| Alert | UUIDv7 | `ALT-YYMMDD-000001`, DB trigger sinh |
| Case | UUIDv7 | `CASE-YYYY-000001`, DB trigger sinh |
| Rule | `TM-xx`, `FRD-xx`, `AUTH-SIG-xx` | Khóa tự nhiên; version tạo khóa ghép |
| Evidence | UUIDv7 | `EVD-YYYY-000001`, DB trigger sinh |
| STR/SAR report | UUIDv7 | `STR-YYYY-000001`, DB trigger sinh |
| Audit log | UUIDv7 | `target_code` lưu mã nghiệp vụ của đối tượng khi có |
| Device | UUIDv7 | SHA-256 fingerprint 64 ký tự hex từ SDK nguồn |
| Watchlist | UUIDv7 | `WL-000001`, DB trigger sinh |

UUID dùng cho quan hệ, API path và tránh va chạm; giao diện luôn ưu tiên mã nghiệp vụ dễ đọc.

## 4. Phân loại dữ liệu

### Reference data bắt buộc

- 34 tỉnh/thành theo đơn vị hành chính áp dụng từ 01/07/2025.
- Danh mục rule, rule version đầu tiên và cấu hình chấm điểm mặc định.
- Được nạp trong baseline vì ứng dụng không thể đánh giá giao dịch nếu thiếu.

### Seed demo

- Nhân sự hệ thống giám sát giao dịch và phát hiện gian lận giả lập: Analyst, Compliance Officer và Admin trong `seeds/staff.py`.
- Watchlist quốc gia FATF công khai trong `seeds/watchlist.py`.
- Hoạt động analyst/case/evidence/report lịch sử trong `seeds/demo_workflow.py`.

### Generator lịch sử

- Hồ sơ khách hàng/tổ chức, account, device và customer-device binding.
- Lịch sử giao dịch normal và các chuỗi giao dịch có chủ đích.
- Auth event và watchlist nội bộ cần cho kịch bản.
- `occurred_at` mô phỏng trong cửa sổ lịch sử; `received_at` có độ trễ nguồn 0,25–2,5 giây.
- Ground-truth label chỉ ghi vào `.local/demo-scenarios.json`, không làm rò nhãn vào database.

### Dữ liệu runtime do backend/DB sinh

- UUIDv7 và business code.
- `created_at`, `updated_at`, `received_at` khi nguồn không truyền, trạng thái job và audit timestamp.
- Session đăng nhập, upload evidence, case activity và thao tác người dùng.

### Dữ liệu engine tính toán

- `risk_score`, `risk_level`, `scored_at`, `scoring_config`.
- `transaction_rule_matches`, alert và regulatory flag.
- Các giá trị này không được generator chèn tay.

## 5. Loại giao dịch và kênh

Loại: chuyển khoản, QR, hóa đơn, thẻ, nạp/rút ví, nộp/rút tiền mặt. Kênh: mobile banking,
internet banking, ứng dụng ví, ATM, quầy, POS và e-commerce. Theo phạm vi đã chọn, tài khoản nguồn
và nhận đều phải tồn tại trong bảng `accounts`; mô hình external counterparty chưa được thêm.

## 6. Kịch bản detection

| Kịch bản chính | Rule kỳ vọng |
|---|---|
| Nộp tiền mặt sát ngưỡng nhiều ngày; nhiều EFT sát ngưỡng | TM-01 |
| Nhận tiền rồi chuyển gần hết | TM-02 |
| Gom tiền từ nhiều người gửi rồi chuyển đi | TM-03 |
| Chu trình chuyển tiền giữ giá trị | TM-04 |
| Số tiền lệch baseline kèm tín hiệu mới | TM-05 |
| Đích/quốc gia watchlist kèm tín hiệu truy cập | TM-06 |
| Tài khoản mới có tần suất và volume lớn | TM-07 |
| Sáu giao dịch trong cửa sổ ngắn | FRD-01 |
| Thiết bị mới kèm IP/auth bất thường | FRD-02 |
| IP mới kèm device/watchlist | FRD-03 |
| Nhiều tín hiệu account takeover | FRD-04 |
| Một device dùng cho nhiều customer | FRD-05 |

Đối chứng gồm giao dịch lớn hợp lệ chỉ mang cờ pháp lý, nộp tiền mặt thuộc diện LVTR nhưng không
đáng ngờ, gia đình dùng chung thiết bị và các false-positive nền như đổi điện thoại, nhận thưởng rồi
chuyển cho người thân, thanh toán hóa đơn dồn dập.

## 7. Phân loại threshold

### Có căn cứ pháp lý/thực tế

- `400.000.000 VND/ngày`: tổng mọi giao dịch tiền mặt của một khách hàng, theo Luật PCRT 2022 và
  Quyết định 11/2023/QĐ-TTg. Đây là nghĩa vụ báo cáo, không tự kết luận đáng ngờ.
- `500.000.000 VND/giao dịch`: báo cáo chuyển tiền điện tử trong nước; `1.000 USD`: giao dịch quốc tế,
  theo Thông tư 27/2025/TT-NHNN.
- `10 triệu/lần`, `20 triệu/ngày`: mốc xác thực sinh trắc học theo Quyết định 2345/QĐ-NHNN; chỉ là
  tham chiếu xác thực, không phải threshold AML cho pass-through/funnel/circular flow.
- `100 triệu/tháng`: hạn mức ví điện tử cá nhân tại một tổ chức theo Thông tư 40/2024/TT-NHNN.

### Cấu hình phát hiện của hệ thống

Toàn bộ cửa sổ thời gian, số lần, tỷ lệ, z-score, trọng số, risk band và alert threshold nằm trong
`rules.parameters` hoặc `system_config`, có version/audit. Mức `20 triệu` của TM-02/03/04 là materiality
default cho demo nhằm loại nhiễu bán lẻ; không phải ngưỡng pháp lý và phải calibration trên dữ liệu thật.

### Chỉ dùng để sinh demo

Phân bố thu nhập, số tiền, tần suất giao dịch, tỷ lệ persona/risk, số lượng khách hàng và khoảng cách
false-positive chỉ phục vụ tính đa dạng của bộ dữ liệu tổng hợp.

Nguồn chính:

- https://vanban.chinhphu.vn/?docid=207710&pageid=27160
- https://vanban.chinhphu.vn/?docid=207824&pageid=27160
- https://vbpl.vn/nganhangnhanuoc/Pages/vbpq-toanvan.aspx?ItemID=182189
- https://www.sbv.gov.vn/vi/web/sbv_portal/w/sbv622854
- https://www.fatf-gafi.org/en/publications/High-risk-and-other-monitored-jurisdictions/Call-for-action-june-2026.html

## 8. Lệnh vận hành

Migration chạy từ thư mục gốc repo:

```powershell
.\.venv\Scripts\python.exe -m alembic -c database\alembic.ini upgrade head
```

Module trong `database/` chạy từ thư mục gốc repo:

```powershell
# Dựng lại demo: tự backup trước khi DROP
.\.venv\Scripts\python.exe -X utf8 -m database.scripts.reset_demo_db --yes

# Chỉ nạp khi database chưa có customer; không xóa dữ liệu
.\.venv\Scripts\python.exe -X utf8 -m database.scripts.reset_demo_db --if-empty

# Generator realtime qua API/Redis worker
.\.venv\Scripts\python.exe -X utf8 -m database.simulator.live_stream --delay 4.2
```

`reset_demo_db` chỉ cho phép database tên `tmfd` hoặc `tmfd_feedback`. Không dùng script này cho
production. Backup và nhãn kiểm thử ở `.local/`, đã được `.gitignore` loại khỏi source package.

## 9. Kiểm thử và điều kiện nghiệm thu

Từ thư mục gốc repo:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest tests\unit -q
.\.venv\Scripts\python.exe -X utf8 tests\run_integration.py
```

Ngoài test pass, cần bảo đảm `python -m alembic check` không phát hiện drift, mọi scenario trong
`.local/demo-scenarios.json` có `ok=true`, frontend build thành công và Redis protocol test không bị skip
trong CI. Dữ liệu là tổng hợp phục vụ học thuật; không dùng như dữ liệu khách hàng thật hoặc bằng chứng
về hiệu quả detection trong production.
