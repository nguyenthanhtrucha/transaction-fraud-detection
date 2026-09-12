# Frontend — Transaction Monitoring and Fraud Detection

ReactJS/Vite console cho Analyst, Compliance Officer và Administrator. Dashboard dùng Chart.js thông qua
`react-chartjs-2`; mọi dữ liệu nghiệp vụ được lấy từ FastAPI.

## Cấu trúc

```text
apps/web/
├── public/              logo và ảnh tĩnh công khai
├── src/
│   ├── api/             HTTP/WebSocket client và response adapters
│   ├── assets/styles/   CSS, theme và design tokens
│   ├── auth/            session context và protected routes
│   ├── components/      form, feedback, data table, Chart.js
│   ├── config/          UI config và RBAC reference
│   ├── hooks/           reusable React hooks
│   ├── layout/          application shell
│   ├── logic/           presentation/view-model logic
│   ├── pages/           route-level screens
│   └── main.jsx         entry point
├── package.json
└── vite.config.js
```

## Chạy

```powershell
Copy-Item .env.example .env
npm ci
npm run dev
npm run build
```

Dev server mặc định: http://localhost:8000. `VITE_API_BASE_URL` phải trỏ tới backend, mặc định
http://localhost:8001; WebSocket URL được suy ra từ cùng origin nếu không cấu hình riêng.

Database demo được chuẩn bị từ thư mục gốc repo (script tự chạy migration trước khi seed):

```powershell
.\.venv\Scripts\python.exe -X utf8 -m database.scripts.reset_demo_db --yes
```

Tài khoản minh họa gồm `mainth`, `khoavm` và `longhd`. Mật khẩu lấy từ
`DEMO_USER_PASSWORD`; script khởi động cục bộ tự sinh giá trị riêng nếu biến này chưa được đặt.

## Source-of-truth và ID

- Không có fallback sang mock data: API unavailable được hiển thị như lỗi.
- UUID được giữ trong row model để điều hướng và gọi API.
- UI hiển thị/tìm kiếm `CUS-`, `TXN-`, `ALT-`, `CASE-`, `STR-`, `EVD-` và số tài khoản.
- Role từ `/auth/me` là authoritative; URL role sai được điều chỉnh.
- RBAC matrix và nhãn giao diện là static UI configuration, không phải dữ liệu nghiệp vụ.

## API mapping chính

| Màn hình | API |
|---|---|
| Dashboard | `/dashboard/summary`, `/queue/status`, `/rules` |
| Alert | `/alerts`, `/alerts/{uuid}` và actions |
| Transaction | `/transactions`, `/transactions/{uuid}` |
| Case/evidence | `/cases`, `/cases/{uuid}`, `/evidence/{uuid}/download` |
| STR/SAR | `/reports` và submit/approve/return/PDF |
| Rule/config | `/rules`, `/config` |
| User/watchlist/audit | `/users`, `/watchlist`, `/audit-logs` |
| Realtime | `WS /ws/alerts` |

Hiệu quả rule/precision chưa được tính từ tập dữ liệu production; frontend không tự chế số liệu khi API
không cung cấp.
