// Operational summary strip — derived from the live /dashboard/summary payload.
// summaryFor(key, threshold, ctx) where ctx = { dash, navCounts, queue, riskLevels }.
// Each tile: label, value, unit?, caption?, tone (number colour), color + icon (tile art).

const dash0 = (v) => (v == null ? '—' : String(v));

function sum(values) {
  return (values || []).reduce((acc, x) => acc + (x.count || 0), 0);
}

export function summaryFor(summaryKey, threshold, ctx = {}) {
  const { dash, navCounts = {}, queue, riskLevels } = ctx;
  // Queue status: passed explicitly, or merged into the shell summary for Admin.
  const Q = queue || dash?.queue || null;
  const A = dash?.alerts || {};
  const T = dash?.transactions || {};
  const C = dash?.cases || {};
  const R = dash?.reports || {};
  // Severity split of alerts that are still OPEN (falls back to the 14-day split
  // on an older API) — keeps "nghiêm trọng" consistent with the open count.
  const sev = A.open_by_severity || A.by_severity || {};
  const t = String(threshold);
  const avg =
    T.average_risk_score != null ? Number(T.average_risk_score).toFixed(1) : '—';
  const redisOk = Q?.redis_connected;
  const workerOk = Q?.worker_seen_in_last_300_seconds;

  const map = {
    alerts: [
      { label: 'Cảnh báo đang mở', value: dash0(A.open_count), caption: 'Trong hàng đợi hiện tại', color: 'red', icon: 'bell-ring' },
      { label: 'Cảnh báo nghiêm trọng', value: dash0((sev.HIGH || 0) + (sev.CRITICAL || 0)), tone: 'danger', caption: 'Ưu tiên xem xét', color: 'orange', icon: 'triangle-alert' },
      { label: 'Chưa có người nhận', value: dash0(A.unassigned_count), caption: 'Cần phân công', color: 'amber', icon: 'inbox' },
      { label: 'Đã chuyển điều tra', value: dash0(A.escalated_count), tone: 'warning', caption: 'Đang ở Compliance', color: 'purple', icon: 'arrow-up-right' },
      { label: 'Ngưỡng tạo cảnh báo', value: t, unit: 'điểm', caption: 'Đọc từ cấu hình hệ thống', color: 'green', icon: 'gauge' },
    ],
    analystDash: [
      { label: 'Cảnh báo', value: dash0(A.open_count), tone: 'danger', caption: 'Chưa có người nhận', color: 'red', icon: 'bell-ring' },
      { label: 'Cảnh báo nghiêm trọng', value: dash0((sev.HIGH || 0) + (sev.CRITICAL || 0)), tone: 'warning', caption: 'Ưu tiên xem xét', color: 'orange', icon: 'triangle-alert' },
      { label: 'Cảnh báo của tôi', value: dash0(navCounts.myAlerts), caption: 'Đang xem xét', color: 'teal', icon: 'inbox' },
      { label: 'Vụ việc', value: dash0(C.open_count), caption: 'Chưa kết thúc điều tra', color: 'purple', icon: 'folder-open' },
    ],
    complianceDash: [
      { label: 'Chờ phê duyệt (vụ việc)', value: dash0(C.pending_approval_count), tone: 'warning', caption: 'Cần quyết định', color: 'orange', icon: 'user-check' },
      { label: 'Báo cáo đã nộp', value: dash0(R.submitted_count), caption: 'Chờ phê duyệt', color: 'blue', icon: 'send' },
      { label: 'Báo cáo nháp', value: dash0(R.draft_count), caption: 'Đang soạn', color: 'slate', icon: 'file-pen' },
      { label: 'Cảnh báo đã chuyển điều tra', value: dash0(A.escalated_count), caption: 'Từ Analyst', color: 'red', icon: 'arrow-up-right' },
    ],
    effectiveness: [
      { label: 'Cảnh báo 14 ngày', value: dash0(sum(A.by_day)), caption: 'Toàn hệ thống', color: 'red', icon: 'bell-ring' },
      { label: 'Vụ việc 14 ngày', value: dash0(sum(C.by_day)), caption: 'Mở từ cảnh báo', color: 'purple', icon: 'folder-open' },
      { label: 'Cảnh báo đang mở', value: dash0(A.open_count), caption: 'Chưa kết luận', color: 'orange', icon: 'triangle-alert' },
      { label: 'Điểm rủi ro trung bình', value: avg, caption: '14 ngày', color: 'blue', icon: 'gauge' },
    ],
    adminDash: [
      { label: 'Ngưỡng tạo cảnh báo', value: t, unit: 'điểm', caption: 'Phiên bản cấu hình hiện tại', color: 'green', icon: 'gauge' },
      { label: 'Giao dịch 14 ngày', value: dash0(T.total), caption: 'Đã tiếp nhận', color: 'blue', icon: 'arrow-left-right' },
      { label: 'Cảnh báo đang mở', value: dash0(A.open_count), caption: 'Toàn hệ thống', color: 'red', icon: 'bell-ring' },
      { label: 'Vụ việc đang mở', value: dash0(C.open_count), caption: 'Đang điều tra', color: 'purple', icon: 'folder-open' },
    ],
    health: [
      { label: 'Redis', value: Q ? (redisOk ? 'Đang chạy' : 'Không kết nối') : '—', tone: Q ? (redisOk ? 'success' : 'danger') : 'neutral', caption: 'Hàng đợi và cảnh báo tức thời', color: Q && !redisOk ? 'red' : 'green', icon: 'database' },
      { label: 'Bộ xử lý nền', value: Q ? (workerOk ? 'Đang chạy' : 'Không chạy') : '—', tone: Q ? (workerOk ? 'success' : 'warning') : 'neutral', caption: 'Chấm điểm giao dịch mới', color: Q && !workerOk ? 'amber' : 'teal', icon: 'cpu' },
      { label: 'Giao dịch lỗi', value: Q ? dash0(Q.jobs?.DEAD) : '—', tone: Q && Q.jobs?.DEAD ? 'warning' : 'neutral', caption: 'Đã hết lượt thử lại', color: 'red', icon: 'circle-x' },
      { label: 'Đang chờ xử lý', value: Q ? dash0((Q.jobs?.READY || 0) + (Q.jobs?.QUEUED || 0) + (Q.jobs?.RUNNING || 0)) : '—', caption: 'Chưa hoàn tất', color: 'blue', icon: 'clock' },
    ],
    threshold: [
      { label: 'Ngưỡng tạo cảnh báo', value: t, unit: 'điểm', tone: 'accent', color: 'green', icon: 'gauge' },
      { label: 'Nghiêm trọng từ', value: dash0(riskLevels?.critical), unit: 'điểm', tone: 'danger', color: 'red', icon: 'shield-alert' },
      { label: 'Cao từ', value: dash0(riskLevels?.high), unit: 'điểm', tone: 'warning', color: 'orange', icon: 'triangle-alert' },
      { label: 'Trung bình từ', value: dash0(riskLevels?.medium), unit: 'điểm', tone: 'caution', color: 'amber', icon: 'circle-alert' },
    ],
  };

  return (map[summaryKey] || []).map((s) => ({
    unit: '',
    caption: '',
    tone: 'neutral',
    ...s,
  }));
}

