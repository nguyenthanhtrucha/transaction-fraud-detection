# Rule, API và STR/SAR

## Bộ quy tắc hiện hành

- `TM-01` cộng cả giao dịch nộp và rút tiền mặt của khách hàng trong cùng ngày, đúng phạm vi của ngưỡng báo cáo giao dịch giá trị lớn.
- `TM-02` và `TM-03` dùng cửa sổ riêng; chỉ cộng cùng tiền tệ và không tính dòng tiền ra xảy ra trước lần nhận đầu tiên trong cửa sổ.
- `TM-04` chỉ kết luận có vòng khi chu trình chứa cạnh của giao dịch đang xét; kết quả bị cắt bởi giới hạn đồ thị được đánh dấu là chưa chắc chắn.
- `TM-05`, `FRD-01`–`FRD-04` dùng cửa sổ, baseline, tuổi thiết bị và hệ số cấu hình trong bảng `rules`.
- TM-07 phát hiện tài khoản mới có số lượng và tổng giá trị giao dịch lớn trong một cửa sổ thời gian xác định. FRD-05 phát hiện trường hợp cùng một thiết bị được sử dụng để giao dịch cho nhiều khách hàng khác nhau.
- `AUTH-SIG-01` tổng hợp bằng chứng OTP/login trong PostgreSQL. Bằng chứng AUTH chỉ được tính một lần trong `FRD-02`/`FRD-04` và không tạo `transaction_rule_matches` độc lập.
- Watchlist chỉ có hiệu lực từ `created_at` đến trước `expires_at`. IP thiếu không được coi là IP mới; quốc gia IP phải do nguồn ingestion tin cậy cung cấp.
- Một lượt đánh giá sử dụng đúng một snapshot cấu hình. `rule_version`, tham số và ID bằng chứng được lưu trong `matched_signals`.

Mốc 400 triệu đồng/ngày của `TM-01` là ngưỡng pháp lý theo Quyết định 11/2023/QĐ-TTg. Các mốc 20 triệu đồng trong `TM-02`–`TM-04` chỉ là cấu hình phát hiện trên dữ liệu minh họa, không phải ngưỡng pháp lý và phải được hiệu chỉnh bằng dữ liệu thực.

Trang **Rule** cho phép `ADMIN` sửa tham số JSON, trọng số, trạng thái và lý do. Hệ thống tăng version, ghi audit, kiểm tra miền tham số và trả `409` khi cập nhật từ phiên bản cũ. Việc đổi cấu hình không tự sửa bằng chứng lịch sử.

## API chính

| Nhóm | Endpoint |
|---|---|
| Rule | `GET /rules`; `GET /rules/parameter-defaults`; `PUT /rules/{code}` |
| Người dùng | `GET/POST /users`; `PATCH /users/{id}` |
| Kiểm toán | `GET /audit-logs` |
| Hồ sơ | `GET /cases`; `GET /cases/{id}`; `POST /cases/{id}/transition` |
| Xác thực nguồn | `POST /auth-events` |
| Bằng chứng | `GET/POST /cases/{id}/evidence`; `GET /evidence/{id}/download` |
| STR/SAR | `GET/POST /reports`; `GET/PATCH /reports/{id}`; `POST .../submit`; `POST .../approve`; `POST .../return`; `GET .../pdf` |

Ingestion kiểm tra múi giờ, thời điểm tương lai, IPv4/IPv6, hai chữ số thập phân, tiền tệ và quan hệ tài khoản/thiết bị. Gửi lại cùng `idempotency_key` và cùng nội dung không chấm lại; nội dung khác trả `409`. Danh sách cảnh báo sắp theo `CRITICAL > HIGH > MEDIUM > LOW` và có phân trang.

## Luồng STR/SAR trong React

1. `mainth` tiếp nhận cảnh báo và mở hồ sơ.
2. Điều tra viên tải bằng chứng khi hồ sơ ở trạng thái `INVESTIGATING`; hệ thống tính SHA-256 và kiểm lại hash khi tải xuống.
3. Người lập lưu báo cáo nháp, chọn kết luận và trình hồ sơ. Chỉ `CONFIRMED_AML` hoặc `CONFIRMED_FRAUD` đủ điều kiện trình STR/SAR.
4. Khi trình báo cáo, hệ thống chụp giao dịch, điểm/rule/version, khách hàng, kết luận và danh sách hash bằng chứng.
5. `khoavm` phê duyệt hồ sơ rồi phê duyệt báo cáo. Người lập không được tự duyệt; báo cáo đã trình có thể bị trả về nháp với lý do.
6. Báo cáo `APPROVED` bị khóa cập nhật và xóa ở PostgreSQL. PDF sử dụng snapshot lúc trình thay vì dữ liệu hoặc cấu hình hiện tại.

PDF chỉ là báo cáo mô phỏng nội bộ; hệ thống không tự gửi cơ quan quản lý.
