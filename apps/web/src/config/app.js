// Static UI configuration for the console shell: roles, navigation, upload limits,
// app metadata. This is NOT business data — it never comes from the API.
// Role vocabulary is unified with the backend: ANALYST / COMPLIANCE_OFFICER / ADMIN.

export const ROLES = {
  ANALYST: {
    key: 'analyst',
    code: 'ANALYST',
    label: 'Analyst',
    initials: 'AN',
    home: 'dashboard',
  },
  COMPLIANCE_OFFICER: {
    key: 'compliance',
    code: 'COMPLIANCE_OFFICER',
    label: 'Compliance Officer',
    initials: 'CO',
    home: 'overview',
  },
  ADMIN: {
    key: 'admin',
    code: 'ADMIN',
    label: 'Administrator',
    initials: 'AD',
    home: 'overview',
  },
};

// URL slug → role code
export const BY_KEY = {
  analyst: 'ANALYST',
  compliance: 'COMPLIANCE_OFFICER',
  admin: 'ADMIN',
};

// role code → URL slug
export const ROLE_KEY = Object.fromEntries(
  Object.values(ROLES).map((r) => [r.code, r.key]),
);

export function roleFromAny(value) {
  if (!value) return null;
  const upper = String(value).trim().toUpperCase();
  if (ROLES[upper]) return upper;
  if (upper === 'ADMINISTRATOR') return 'ADMIN';
  return BY_KEY[String(value).trim().toLowerCase()] || null;
}

export const NAV_BY_ROLE = {
  ANALYST: [
    {
      label: 'Giám sát',
      items: [
        { id: 'dashboard', label: 'Bảng điều khiển', icon: 'layout-dashboard' },
        { id: 'alerts', label: 'Cảnh báo cần xử lý', icon: 'bell-ring', countKey: 'openAlerts', countTone: 'danger' },
        { id: 'mywork', label: 'Cảnh báo của tôi', icon: 'inbox', countKey: 'myAlerts' },
      ],
    },
    {
      label: 'Giao dịch',
      items: [{ id: 'transactions', label: 'Tra cứu giao dịch', icon: 'arrow-left-right' }],
    },
    {
      label: 'Điều tra',
      items: [{ id: 'cases', label: 'Danh sách vụ việc', icon: 'folder-open', countKey: 'openCases' }],
    },
  ],
  COMPLIANCE_OFFICER: [
    {
      label: 'Tuân thủ',
      items: [
        { id: 'overview', label: 'Tổng quan tuân thủ', icon: 'layout-dashboard' },
        { id: 'cases', label: 'Vụ việc đã chuyển cấp', icon: 'folder-open', countKey: 'escalatedCases' },
        { id: 'approvals', label: 'Chờ phê duyệt', icon: 'user-check', countKey: 'pendingApprovals', countTone: 'danger' },
      ],
    },
    {
      label: 'Điều tra',
      items: [
        { id: 'alerts', label: 'Cảnh báo', icon: 'bell-ring', countKey: 'openAlerts' },
        { id: 'transactions', label: 'Lịch sử giao dịch', icon: 'arrow-left-right' },
      ],
    },
    {
      label: 'Báo cáo',
      items: [
        { id: 'reports', label: 'Báo cáo STR / SAR', icon: 'file-text' },
        { id: 'effectiveness', label: 'Hiệu quả quy tắc', icon: 'chart-no-axes-column' },
        { id: 'audit', label: 'Dấu vết kiểm toán', icon: 'scroll-text' },
      ],
    },
  ],
  ADMIN: [
    {
      label: 'Tổng quan',
      items: [
        { id: 'overview', label: 'Tổng quan quản trị', icon: 'layout-dashboard' },
        { id: 'health', label: 'Tình trạng hệ thống', icon: 'activity' },
      ],
    },
    {
      label: 'Cấu hình phát hiện',
      items: [
        { id: 'rules', label: 'Quy tắc giám sát', icon: 'sliders-horizontal' },
        { id: 'threshold', label: 'Ngưỡng & trọng số', icon: 'gauge' },
        { id: 'watchlist', label: 'Danh sách theo dõi', icon: 'list-checks' },
      ],
    },
    {
      label: 'Phân quyền',
      items: [
        { id: 'users', label: 'Người dùng', icon: 'users' },
        { id: 'roles', label: 'Vai trò & quyền', icon: 'key-round' },
        { id: 'audit', label: 'Dấu vết kiểm toán', icon: 'scroll-text' },
      ],
    },
  ],
};

// Evidence upload constraints — must not exceed the backend's max_evidence_bytes (10 MB).
export const MAX_UPLOAD_MB = 10;
export const ALLOWED_EXT = ['pdf', 'png', 'jpg', 'jpeg', 'csv', 'xlsx', 'txt', 'log', 'json', 'zip'];

export const APP_VERSION = 'v0.1.0';
export const ENVIRONMENT = 'KẾT NỐI TRỰC TIẾP';

export function formatFreshness(date = new Date()) {
  const iso = date.toISOString().replace('T', ' ').slice(0, 16);
  return `Dữ liệu mới nhất ${iso} UTC`;
}

