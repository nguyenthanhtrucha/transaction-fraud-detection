// Typed wrappers around every backend route the console uses.
// Keep this file a thin, faithful mirror of the FastAPI surface — no shaping here
// (that belongs in adapters.js).
import { API_BASE_URL } from './config.js';
import { ApiError, download, networkError, request, setTokens } from './http.js';

// ---------------------------------------------------------------------------
// auth
// ---------------------------------------------------------------------------
export async function login(username, password) {
  let res;
  try {
    res = await fetch(`${API_BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
  } catch {
    throw networkError();
  }
  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    const fallback = res.status === 401 ? 'Sai tên đăng nhập hoặc mật khẩu' : `Máy chủ lỗi (${res.status})`;
    throw new ApiError(res.status, typeof detail?.detail === 'string' ? detail.detail : fallback, detail);
  }
  const data = await res.json();
  setTokens(data.access_token, data.refresh_token);
  return data;
}

export const getMe = () => request('/auth/me');
export const updateMe = (payload) => request('/auth/me', { method: 'PATCH', body: payload });
// avatar: data URL (PNG/JPEG/WEBP) or null to remove.
export const updateAvatar = (avatar) => request('/auth/me/avatar', { method: 'PUT', body: { avatar } });
export const changePassword = (currentPassword, newPassword) =>
  request('/auth/change-password', {
    method: 'POST',
    body: { current_password: currentPassword, new_password: newPassword },
  });
export const logout = (refreshToken) =>
  request('/auth/logout', { method: 'POST', body: { refresh_token: refreshToken } });

// ---------------------------------------------------------------------------
// dashboard
// ---------------------------------------------------------------------------
export const getDashboardSummary = (days = 14) =>
  request('/dashboard/summary', { query: { days } });

// ---------------------------------------------------------------------------
// alerts
// ---------------------------------------------------------------------------
// `status` may be one status or an array; `envelope: true` returns
// { items, total, limit, offset, by_severity } instead of a bare array.
export const listAlerts = (params = {}) =>
  request('/alerts', {
    query: {
      status_filter: Array.isArray(params.status) ? params.status.join(',') : params.status,
      severity: params.severity,
      assigned_to: params.assignedTo,
      unassigned: params.unassigned,
      q: params.q,
      envelope: params.envelope,
      limit: params.limit,
      offset: params.offset,
    },
  });

export const getAlert = (alertId) => request(`/alerts/${alertId}`);
export const getAlertExplanation = (alertId) => request(`/alerts/${alertId}/explanation`);
export const acknowledgeAlert = (alertId) =>
  request(`/alerts/${alertId}/acknowledge`, { method: 'POST' });
export const dismissAlert = (alertId, reason) =>
  request(`/alerts/${alertId}/dismiss`, { method: 'POST', body: { reason } });
export const openCaseFromAlert = (alertId) =>
  request(`/alerts/${alertId}/case`, { method: 'POST' });

// ---------------------------------------------------------------------------
// transactions
// ---------------------------------------------------------------------------
export const listTransactions = (params = {}) =>
  request('/transactions', {
    query: {
      q: params.q,
      status: params.status,
      window: params.window,
      flagged: params.flagged,
      min_score: params.minScore,
      limit: params.limit,
      offset: params.offset,
    },
  });

export const getTransaction = (transactionId) => request(`/transactions/${transactionId}`);

// ---------------------------------------------------------------------------
// cases
// ---------------------------------------------------------------------------
export const listCases = (params = {}) =>
  request('/cases', { query: { alert_id: params.alertId, limit: params.limit, offset: params.offset } });
export const getCase = (caseId) => request(`/cases/${caseId}`);
export const transitionCase = (caseId, status, conclusion) =>
  request(`/cases/${caseId}/transition`, {
    method: 'POST',
    body: conclusion ? { status, conclusion } : { status },
  });
export const listCaseEvidence = (caseId) => request(`/cases/${caseId}/evidence`);
export const uploadCaseEvidence = (caseId, file, expectedSha256) => {
  const form = new FormData();
  form.append('file', file);
  if (expectedSha256) form.append('expected_sha256', expectedSha256);
  return request(`/cases/${caseId}/evidence`, { method: 'POST', body: form });
};
export const downloadEvidence = (evidenceId, filename) =>
  download(`/evidence/${evidenceId}/download`, filename);

// ---------------------------------------------------------------------------
// reports (STR / SAR)
// ---------------------------------------------------------------------------
export const listReports = (caseId) => request('/reports', { query: { case_id: caseId } });
export const getReport = (reportId) => request(`/reports/${reportId}`);
export const createReport = (caseId, narrative) =>
  request('/reports', { method: 'POST', body: { case_id: caseId, narrative } });
export const editReport = (reportId, expectedVersion, narrative) =>
  request(`/reports/${reportId}`, {
    method: 'PATCH',
    body: { expected_version: expectedVersion, narrative },
  });
export const reportAction = (reportId, action, expectedVersion, reason) =>
  request(`/reports/${reportId}/${action}`, {
    method: 'POST',
    body: { expected_version: expectedVersion, reason: reason || null },
  });
export const downloadReportPdf = (reportId) =>
  download(`/reports/${reportId}/pdf`, `STR-SAR-${reportId}.pdf`);

// ---------------------------------------------------------------------------
// rules
// ---------------------------------------------------------------------------
export const listRules = () => request('/rules');
export const getRuleParameterDefaults = () => request('/rules/parameter-defaults');
export const updateRule = (ruleCode, payload) =>
  request(`/rules/${ruleCode}`, { method: 'PUT', body: payload });

// ---------------------------------------------------------------------------
// system configuration (threshold, risk levels, group weights)
// ---------------------------------------------------------------------------
export const getConfig = () => request('/config');
export const updateConfig = (key, value, expectedVersion, reason) =>
  request(`/config/${key}`, {
    method: 'PUT',
    body: { value, expected_version: expectedVersion, reason },
  });

// ---------------------------------------------------------------------------
// watchlist
// ---------------------------------------------------------------------------
export const listWatchlist = (params = {}) =>
  request('/watchlist', {
    query: {
      entity_type: params.entityType,
      is_active: params.isActive,
      q: params.q,
      limit: params.limit,
      offset: params.offset,
    },
  });
export const createWatchlist = (payload) => request('/watchlist', { method: 'POST', body: payload });
export const updateWatchlist = (watchlistId, payload) =>
  request(`/watchlist/${watchlistId}`, { method: 'PATCH', body: payload });
export const deactivateWatchlist = (watchlistId, reason) =>
  request(`/watchlist/${watchlistId}`, { method: 'DELETE', query: { reason } });

// ---------------------------------------------------------------------------
// users
// ---------------------------------------------------------------------------
export const listUsers = (params = {}) =>
  request('/users', {
    query: {
      role: params.role,
      is_active: params.isActive,
      q: params.q,
      limit: params.limit,
      offset: params.offset,
    },
  });
export const createUser = (payload) => request('/users', { method: 'POST', body: payload });
export const updateUser = (userId, payload) =>
  request(`/users/${userId}`, { method: 'PATCH', body: payload });
export const unlockUserLogin = (userId, reason) =>
  request(`/users/${userId}/unlock-login`, { method: 'POST', body: { reason } });

// ---------------------------------------------------------------------------
// audit logs
// ---------------------------------------------------------------------------
export const listAuditLogs = (params = {}) =>
  request('/audit-logs', {
    query: {
      action: params.action,
      target_table: params.targetTable,
      target_id: params.targetId,
      user_id: params.userId,
      role: params.role,
      q: params.q,
      since: params.since,
      limit: params.limit,
      offset: params.offset,
    },
  });

// ---------------------------------------------------------------------------
// queue administration (ADMIN)
// ---------------------------------------------------------------------------
export const getQueueStatus = () => request('/queue/status');
export const listQueueJobs = (status = 'DEAD', limit = 50, offset = 0) =>
  request('/queue/jobs', { query: { status, limit, offset } });
export const redriveJob = (transactionId, expectedGeneration, reason) =>
  request(`/queue/jobs/${transactionId}/redrive`, {
    method: 'POST',
    body: { expected_generation: expectedGeneration, reason },
  });

