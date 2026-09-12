// Page-header action buttons per screen. Each carries a semantic `action` id that
// AppShell maps to a real API call (or a confirm dialog that ends in one).
// Administrator is read-only on alerts/cases → no business actions there.

const CREATE_ACTION = {
  cases: { action: 'create', label: 'Vụ việc mới', icon: 'folder-plus' },
  reports: { action: 'create', label: 'Báo cáo mới', icon: 'file-text' },
  rules: { action: 'create', label: 'Quy tắc mới', icon: 'sliders-horizontal' },
  watchlist: { action: 'create', label: 'Thêm mục', icon: 'list-checks' },
  users: { action: 'create', label: 'Thêm người dùng', icon: 'user-plus' },
};

// These lists refresh themselves (realtime stream + periodic reload) — no manual
// "Làm mới" button.
const LIVE_LISTS = new Set(['queue', 'myalerts', 'alerts', 'transactions', 'cases', 'approvals']);

// Alert detail actions follow the alert's lifecycle, so only the next valid
// steps are ever offered. Claiming, analysing and opening a case is Analyst
// work; Compliance Officer only follows an escalated alert to its case.
//   OPEN       → Nhận cảnh báo (Analyst; a case is opened from "Cảnh báo của tôi")
//   IN_REVIEW  → Bỏ qua · Tạo vụ việc — only for the assigned Analyst
//   ESCALATED / CLOSED → Mở vụ việc (any business role)
//   DISMISSED  → nothing
function alertActions(alert, { roleCode, userId }) {
  if (!alert) return [];
  const analyst = roleCode === 'ANALYST';
  switch (alert.status) {
    case 'OPEN':
      return analyst ? [{ action: 'take-alert', label: 'Nhận cảnh báo', icon: 'hand', variant: 'primary' }] : [];
    case 'IN_REVIEW': {
      const mine = !alert.assigned_to || alert.assigned_to === userId;
      if (!analyst || !mine) return [];
      return [
        { action: 'dismiss-alert', label: 'Bỏ qua cảnh báo', icon: 'circle-slash', variant: 'secondary' },
        { action: 'create-case-from-alert', label: 'Tạo vụ việc', icon: 'folder-plus', variant: 'primary' },
      ];
    }
    case 'ESCALATED':
    case 'CLOSED':
      return alert.case_id
        ? [{ action: 'open-case', label: 'Mở vụ việc', icon: 'folder-open', variant: 'secondary' }]
        : [];
    default:
      return [];
  }
}

export function pageActions(cfg, roleCode, isAdminReadOnly, ctx = {}) {
  if (isAdminReadOnly) return [];

  if (cfg.kind === 'list') {
    if (CREATE_ACTION[cfg.list]) {
      return [{ ...CREATE_ACTION[cfg.list], variant: 'primary' }];
    }
    if (LIVE_LISTS.has(cfg.list)) return [];
    return [{ action: 'refresh', label: 'Làm mới', icon: 'refresh-cw', variant: 'secondary' }];
  }

  if (cfg.kind === 'alertDetail') {
    if (roleCode === 'ADMIN') return [];
    return alertActions(ctx.alert, { roleCode, userId: ctx.userId });
  }

  // txnDetail / caseWorkspace drive their own actions from the loaded record's
  // state (the backend state machine decides what is allowed).
  return [];
}

