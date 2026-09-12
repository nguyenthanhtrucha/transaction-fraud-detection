// expect. The backend is the source of truth; shaping lives here so pages and
// `logic/` stay declarative. Rows keep the UUID in `id` (routing, API calls) and
// display the business code in `code` — never a truncated UUID.
import { fmtDateTime, fmtMoney, fmtScore, riskKey } from '../logic/format.js';

const WATCHLIST_TYPE_LABEL = {
  ACCOUNT: 'Tài khoản',
  DEVICE: 'Thiết bị',
  IP: 'Địa chỉ IP',
  COUNTRY: 'Quốc gia',
  CUSTOMER: 'Khách hàng',
};

export const WATCHLIST_SOURCE_LABEL = {
  FATF: 'FATF',
  SBV: 'Ngân hàng Nhà nước',
  LAW_ENFORCEMENT: 'Cơ quan công an',
  INTERNAL: 'Nội bộ',
};

export const TX_TYPE_LABEL = {
  TRANSFER: 'Chuyển khoản',
  QR_PAYMENT: 'Thanh toán QR',
  BILL_PAYMENT: 'Thanh toán hoá đơn',
  CARD_PAYMENT: 'Thanh toán thẻ',
  WALLET_TOPUP: 'Nạp ví điện tử',
  WALLET_WITHDRAW: 'Rút tiền từ ví',
  CASH_DEPOSIT: 'Nộp tiền mặt',
  CASH_WITHDRAWAL: 'Rút tiền mặt',
};

export const CHANNEL_LABEL = {
  MOBILE_BANKING: 'Mobile banking',
  INTERNET_BANKING: 'Internet banking',
  EWALLET_APP: 'Ứng dụng ví',
  ATM: 'ATM',
  COUNTER: 'Tại quầy',
  POS: 'Máy POS',
  ECOMMERCE: 'Thương mại điện tử',
};

// Legal reporting obligations (not risk signals).
export const REGULATORY_LABEL = {
  LVTR_CASH: 'Báo cáo tiền mặt giá trị lớn',
  EFT_DOMESTIC: 'Báo cáo chuyển tiền điện tử',
};

export const CUSTOMER_TYPE_LABEL = { INDIVIDUAL: 'Cá nhân', BUSINESS: 'Tổ chức / hộ kinh doanh' };
export const CUSTOMER_RISK_LABEL = { LOW: 'Thấp', MEDIUM: 'Trung bình', HIGH: 'Cao' };

export const txTypeLabel = (value) => TX_TYPE_LABEL[value] || value || '—';
export const channelLabel = (value) => CHANNEL_LABEL[value] || value || '—';
export const regulatoryText = (flags) =>
  (flags || []).length ? flags.map((f) => REGULATORY_LABEL[f] || f).join(' · ') : 'Không';

const AUDIT_ACTION_LABEL = {
  ACKNOWLEDGE_ALERT: 'Nhận cảnh báo',
  DISMISS_ALERT: 'Bỏ qua cảnh báo',
  OPEN_CASE: 'Mở vụ việc',
  LINK_ALERT_CASE: 'Gộp cảnh báo vào vụ việc',
  TRANSITION_CASE: 'Chuyển trạng thái vụ việc',
  UPDATE_RULE: 'Cập nhật quy tắc',
  UPDATE_CONFIG: 'Cập nhật cấu hình hệ thống',
  CREATE_USER: 'Tạo người dùng',
  UPDATE_USER: 'Cập nhật người dùng',
  UNLOCK_LOGIN: 'Mở khoá đăng nhập',
  UPDATE_PROFILE: 'Cập nhật thông tin cá nhân',
  CHANGE_PASSWORD: 'Đổi mật khẩu',
  CREATE_WATCHLIST: 'Thêm mục theo dõi',
  UPDATE_WATCHLIST: 'Sửa mục theo dõi',
  DEACTIVATE_WATCHLIST: 'Ngừng theo dõi',
  CREATE_REPORT: 'Tạo báo cáo STR/SAR',
  EDIT_REPORT: 'Sửa báo cáo',
  SUBMIT_REPORT: 'Trình báo cáo',
  APPROVE_REPORT: 'Phê duyệt báo cáo',
  RETURN_REPORT: 'Trả lại báo cáo',
  EXPORT_REPORT_PDF: 'Xuất PDF báo cáo',
  UPLOAD_EVIDENCE: 'Tải bằng chứng',
  REDRIVE_JOB: 'Chạy lại job hàng đợi',
};

export function auditActionLabel(action) {
  return AUDIT_ACTION_LABEL[action] || action;
}

// --- alerts -----------------------------------------------------------------
export function alertRow(a) {
  return {
    id: a.alert_id,
    code: a.alert_code || '—',
    level: riskKey(a.risk_level || a.severity),
    severity: a.severity,
    score: fmtScore(a.risk_score),
    customer: a.customer_name || '—',
    customerId: a.customer_code || '',
    amount: fmtMoney(a.amount, a.currency),
    type: txTypeLabel(a.transaction_type),
    corridor: a.corridor || '—',
    rules: a.matched_rule_count ?? 0,
    status: a.status,
    sla: a.sla_hours_remaining,
    created: fmtDateTime(a.created_at),
    createdAt: a.created_at,
    assignee: a.assignee_username || '—',
    assignedTo: a.assigned_to || null,
    transactionId: a.transaction_id,
    txRef: a.transaction_ref || '',
    caseId: a.case_id || null,
    caseCode: a.case_code || null,
  };
}

// --- transactions ---------------------------------------------------------
export function transactionRow(t) {
  return {
    id: t.transaction_id,
    code: t.transaction_ref || '—',
    timestamp: fmtDateTime(t.occurred_at),
    occurredAt: t.occurred_at,
    customer: t.customer_name || '—',
    customerCode: t.customer_code || '',
    account: t.source_account || t.destination_account || '—',
    counterparty: t.counterparty_name || '—',
    amount: fmtMoney(t.amount, t.currency),
    type: txTypeLabel(t.transaction_type),
    channel: channelLabel(t.channel),
    corridor: t.corridor || '—',
    score: fmtScore(t.risk_score),
    status: t.status,
    level: riskKey(t.risk_level),
  };
}

// --- cases ---------------------------------------------------------------
export function caseRow(c) {
  return {
    id: c.case_id,
    code: c.case_code || '—',
    title: c.title || '—',
    alerts: c.alert_count ?? 0,
    level: riskKey(c.risk_level || c.alert_severity),
    status: c.status,
    conclusion: c.conclusion || null,
    owner: c.opened_by_username || '—',
    opened: fmtDateTime(c.opened_at),
    openedAt: c.opened_at,
    sla: c.sla_hours_remaining,
    alertId: c.alert_id,
    customer: c.customer_name || '—',
    customerCode: c.customer_code || '',
    amount: fmtMoney(c.amount, c.currency),
  };
}

// --- approvals (derived: cases pending + reports submitted) -----------------
const CONCLUSION_LABEL = {
  CONFIRMED_FRAUD: 'Xác nhận gian lận',
  CONFIRMED_AML: 'Xác nhận rửa tiền',
  FALSE_POSITIVE: 'Cảnh báo sai',
  INCONCLUSIVE: 'Chưa kết luận được',
};

export function approvalRowFromCase(c) {
  return {
    id: c.case_id,
    code: c.case_code || '—',
    kind: 'case',
    kindLabel: 'Kết luận vụ việc',
    title: c.title || '—',
    outcome: c.conclusion ? `Đề xuất: ${CONCLUSION_LABEL[c.conclusion] || c.conclusion}` : 'Chờ kết luận điều tra',
    requested: c.opened_by_username || '—',
    requestedAt: fmtDateTime(c.opened_at),
    status: c.status,
    sla: c.sla_hours_remaining,
  };
}
export function approvalRowFromReport(r) {
  return {
    id: r.report_id,
    code: r.report_code || '—',
    kind: 'report',
    kindLabel: 'Báo cáo STR/SAR',
    title: `Báo cáo ${r.subject || r.report_code}`,
    outcome: 'Duyệt nộp báo cáo STR/SAR',
    requested: r.prepared_by_username || '—',
    requestedAt: fmtDateTime(r.submitted_at || r.created_at),
    status: r.status,
    sla: null,
  };
}

// --- reports ------------------------------------------------------------
export function reportRow(r) {
  return {
    id: r.report_id,
    code: r.report_code || '—',
    subject: r.subject || '—',
    caseId: r.case_id,
    caseCode: r.case_code || '—',
    status: r.status,
    author: r.prepared_by_username || '—',
    updated: fmtDateTime(r.updated_at || r.created_at),
    version: r.version,
    isLocked: r.is_locked,
    hasSnapshot: Boolean(r.snapshot),
    narrative: r.narrative,
    caseStatus: r.case_status,
    caseConclusion: r.case_conclusion,
    raw: r,
  };
}

// --- audit logs -------------------------------------------------------------
export function auditRow(x) {
  return {
    id: x.audit_id,
    timestamp: fmtDateTime(x.created_at),
    actor: x.actor_username || '—',
    role: x.actor_role || '—',
    action: auditActionLabel(x.action),
    target: x.target_code || x.target_table || '—',
    reason: x.reason || '—',
    raw: x,
  };
}

// --- rules ------------------------------------------------------------------
export function ruleRow(r) {
  return {
    id: r.rule_code,
    name: r.rule_name,
    group: r.rule_group,
    version: `v${r.version}`,
    versionNum: r.version,
    weight: r.weight,
    matches: r.alert_count ?? '—',
    precision: r.precision == null ? '—' : `${(Number(r.precision) * 100).toFixed(1)}%`,
    status: r.is_active ? 'ACTIVE' : 'DISABLED',
    parameters: r.parameters,
    isActive: r.is_active,
    isStandalone: r.is_standalone_alert,
    raw: r,
  };
}

// --- watchlist ------------------------------------------------------------
export function watchlistRow(w) {
  return {
    id: w.watchlist_id,
    code: w.watchlist_code || '—',
    entity: w.entity_value,
    entityType: w.entity_type,
    type: WATCHLIST_TYPE_LABEL[w.entity_type] || w.entity_type,
    sourceLabel: WATCHLIST_SOURCE_LABEL[w.source] || w.source || '—',
    reason: w.reason || '',
    added: fmtDateTime(w.effective_from || w.created_at),
    expiresAt: w.expires_at,
    status: w.is_active ? 'ACTIVE' : 'DISABLED',
    isActive: w.is_active,
    raw: w,
  };
}

// --- users ------------------------------------------------------------------
export function userRow(u) {
  return {
    id: u.user_id,
    name: u.full_name,
    user: u.username,
    email: u.email,
    role: u.role,
    team: u.team || '—',
    lastLogin: u.last_login ? fmtDateTime(u.last_login) : '—',
    status: u.is_active ? 'ACTIVE' : 'DISABLED',
    isActive: u.is_active,
    raw: u,
  };
}

