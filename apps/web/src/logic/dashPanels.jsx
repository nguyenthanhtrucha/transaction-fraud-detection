// Dashboard panel descriptors, built from the live /dashboard/summary payload
// (plus queue status for health and the rule list for effectiveness).
import React from 'react';
import { col, cells } from './columns.jsx';
import { Badge, StatusBadge } from '../components/index.js';

// Service state for the health page: running / not running (never "Vô hiệu",
// which would suggest someone switched it off on purpose).
function running(ok, offLabel) {
  return (
    <Badge tone={ok ? 'success' : 'danger'} size="sm" icon={ok ? 'circle-check' : 'circle-x'}>
      {ok ? 'Đang chạy' : offLabel}
    </Badge>
  );
}

const SEV_LABEL = { CRITICAL: 'Nghiêm trọng', HIGH: 'Cao', MEDIUM: 'Trung bình', LOW: 'Thấp' };
const SEV_LEVEL = { CRITICAL: 'critical', HIGH: 'high', MEDIUM: 'medium', LOW: 'low' };

function panel(p) {
  return { flex: '1 1 340px', meta: '', padding: 'md', panelStyle: { width: '100%' }, defCols: 2, ...p };
}

// The API only returns days that have data; pad to a fixed window so a single
// busy day does not stretch into one full-width bar.
const WINDOW_DAYS = 14;
function padDays(rows, n = WINDOW_DAYS) {
  const byDate = Object.fromEntries((rows || []).map((r) => [String(r.date), r.count || 0]));
  const today = new Date();
  const out = [];
  for (let i = n - 1; i >= 0; i -= 1) {
    const d = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() - i));
    const key = d.toISOString().slice(0, 10);
    out.push({ date: key, count: byDate[key] || 0 });
  }
  return out;
}
function byDayValues(rows) {
  return padDays(rows).map((r) => r.count);
}
function byDayLabels(rows) {
  return padDays(rows).map((r) => `${r.date.slice(8, 10)}/${r.date.slice(5, 7)}`);
}
function distFrom(map) {
  return ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
    .map((k) => ({ level: SEV_LEVEL[k], label: SEV_LABEL[k], count: (map || {})[k] || 0 }))
    .filter((x) => x.count > 0 || true);
}

export function dashPanels(kind, { threshold, go, data = {} }) {
  const c = cells(threshold);
  const A = data.alerts || {};
  const T = data.transactions || {};
  const C = data.cases || {};
  const R = data.reports || {};

  if (kind === 'analystDash') {
    const mini = {
      isTable: true,
      columns: [
        col('code', 'Cảnh báo', { mono: true, width: 170 }),
        col('level', 'Rủi ro', { width: 96, render: (x) => c.risk(x.level) }),
        col('score', 'Điểm', { width: 110, render: (x) => c.score(x.score, 64) }),
        col('customer', 'Khách hàng', { wrap: true }),
        col('sla', 'Hạn xử lý', { width: 104, render: (x) => c.sla(x.sla) }),
      ],
      rows: data.topAlerts || [],
      onRowClick: (row) => go(`/app/analyst/alerts/${row.id}`),
    };
    return [
      panel({
        title: 'Cảnh báo theo ngày',
        meta: `${data.window_days || 14} ngày gần nhất`,
        flex: '2 1 460px',
        isTrend: true,
        values: byDayValues(A.by_day),
        labels: byDayLabels(A.by_day),
        unit: 'cảnh báo',
      }),
      panel({
        title: 'Phân bố theo mức rủi ro',
        meta: `${A.open_count ?? 0} cảnh báo`,
        isDist: true,
        items: distFrom(A.open_by_severity || A.by_severity),
      }),
      panel({ title: 'Cảnh báo ưu tiên', meta: 'Mới nhất', flex: '2 1 460px', padding: 'none', ...mini }),
      panel({
        title: 'Tình hình',
        isDefs: true,
        defCols: 1,
        defs: [
          { label: 'Cảnh báo', value: String(A.open_count ?? '—'), mono: true },
          { label: 'Chưa có người nhận', value: String(A.unassigned_count ?? '—'), mono: true },
          { label: 'Đã chuyển điều tra', value: String(A.escalated_count ?? '—'), mono: true },
          { label: 'Vụ việc', value: String(C.open_count ?? '—'), mono: true },
          {
            label: 'Điểm rủi ro trung bình',
            value: T.average_risk_score != null ? Number(T.average_risk_score).toFixed(1) : '—',
            mono: true,
          },
        ],
      }),
    ];
  }

  if (kind === 'complianceDash') {
    return [
      panel({
        title: 'Vụ việc mở theo ngày',
        meta: `${data.window_days || 14} ngày gần nhất`,
        flex: '2 1 460px',
        isTrend: true,
        values: byDayValues(C.by_day),
        labels: byDayLabels(C.by_day),
        unit: 'vụ việc',
      }),
      panel({
        title: 'Vụ việc theo trạng thái',
        meta: 'Toàn hệ thống',
        isDist: true,
        items: [
          { level: 'critical', label: 'Chờ phê duyệt', count: (C.by_status || {}).PENDING_APPROVAL || 0 },
          { level: 'high', label: 'Đang điều tra', count: (C.by_status || {}).INVESTIGATING || 0 },
          { level: 'medium', label: 'Đang xử lý', count: (C.by_status || {}).OPEN || 0 },
          { level: 'low', label: 'Đã đóng', count: (C.by_status || {}).CLOSED || 0 },
        ],
      }),
      panel({
        title: 'Chờ quyết định của bạn',
        meta: `${(data.approvals || []).length} hồ sơ`,
        flex: '2 1 460px',
        padding: 'none',
        isTable: true,
        columns: [
          col('code', 'Mã', { mono: true, width: 160 }),
          col('title', 'Nội dung', { wrap: true }),
          col('owner', 'Phụ trách', { mono: true, width: 120 }),
          col('sla', 'Hạn xử lý', { width: 104, render: (x) => c.sla(x.sla, '48h xem xét') }),
        ],
        rows: data.approvals || [],
        onRowClick: (row) => go(`/app/compliance/cases/${row.id}`),
      }),
      panel({
        title: 'Báo cáo STR / SAR',
        isDefs: true,
        defCols: 1,
        defs: [
          { label: 'Bản nháp', value: String(R.draft_count ?? '—'), mono: true },
          { label: 'Chờ phê duyệt', value: String(R.submitted_count ?? '—'), mono: true },
          { label: 'Đã phê duyệt', value: String((R.by_status || {}).APPROVED ?? '—'), mono: true },
        ],
      }),
    ];
  }

  if (kind === 'effectiveness') {
    const rules = data.rules || [];
    return [
      panel({
        title: 'Danh mục quy tắc',
        meta: `${rules.length} quy tắc`,
        flex: '1 1 100%',
        padding: 'none',
        isTable: true,
        columns: [
          col('id', 'Quy tắc', { mono: true, width: 120 }),
          col('name', 'Tên quy tắc', { wrap: true, align: 'left' }),
          col('group', 'Nhóm', { mono: true, width: 120 }),
          col('weight', 'Trọng số', { align: 'right', mono: true, width: 96 }),
          col('precision', 'Precision', { align: 'right', mono: true, width: 96 }),
          col('status', 'Trạng thái', { width: 120, render: (x) => c.status(x.status) }),
        ],
        rows: rules,
      }),
      panel({
        title: 'Cảnh báo theo ngày',
        meta: `${data.window_days || 14} ngày`,
        flex: '2 1 460px',
        isTrend: true,
        values: byDayValues(A.by_day),
        labels: byDayLabels(A.by_day),
        unit: 'cảnh báo',
      }),
      panel({
        isNote: true,
        title: 'Ghi chú',
        note: `Tỷ lệ alert→case tổng thể: ${data.effectiveness?.alert_to_case_rate == null ? '—' : `${(data.effectiveness.alert_to_case_rate * 100).toFixed(1)}%`}; precision tổng thể: ${data.effectiveness?.precision == null ? '—' : `${(data.effectiveness.precision * 100).toFixed(1)}%`}. Precision được tính trên các case có kết luận CONFIRMED_FRAUD hoặc CONFIRMED_AML.`,
      }),
    ];
  }

  if (kind === 'adminDash') {
    return [
      panel({
        title: 'Cấu hình phát hiện',
        isDefs: true,
        defs: [
          { label: 'Ngưỡng tạo cảnh báo', value: `${threshold} điểm`, mono: true },
          { label: 'Giao dịch (cửa sổ)', value: String(T.total ?? '—'), mono: true },
          { label: 'Cảnh báo đang mở', value: String(A.open_count ?? '—'), mono: true },
          { label: 'Vụ việc đang mở', value: String(C.open_count ?? '—'), mono: true },
          { label: 'Chờ phê duyệt', value: String(C.pending_approval_count ?? '—'), mono: true },
          { label: 'Báo cáo đã trình', value: String(R.submitted_count ?? '—'), mono: true },
        ],
      }),
      panel({
        title: 'Giao dịch theo ngày',
        meta: `${data.window_days || 14} ngày`,
        flex: '1 1 380px',
        isTrend: true,
        values: byDayValues(T.by_day),
        labels: byDayLabels(T.by_day),
        unit: 'giao dịch',
      }),
    ];
  }

  if (kind === 'health') {
    const q = data.queue || {};
    const jobs = q.jobs || {};
    return [
      panel({
        title: 'Giao dịch theo ngày',
        meta: `${data.window_days || 14} ngày`,
        flex: '2 1 460px',
        isTrend: true,
        values: byDayValues(T.by_day),
        labels: byDayLabels(T.by_day),
        unit: 'giao dịch',
      }),
      panel({
        title: 'Dịch vụ',
        isDefs: true,
        defCols: 1,
        defs: [
          { label: 'Redis', value: running(q.redis_connected, 'Không kết nối') },
          { label: 'Bộ xử lý nền', value: running(q.worker_seen_in_last_300_seconds, 'Không chạy') },
        ],
      }),
      panel({
        title: 'Hàng đợi xử lý giao dịch',
        flex: '1 1 100%',
        isDefs: true,
        defs: [
          { label: 'Chờ đưa vào hàng đợi', value: String(jobs.READY ?? '—'), mono: true },
          { label: 'Đã vào hàng đợi', value: String(jobs.QUEUED ?? '—'), mono: true },
          { label: 'Đang xử lý', value: String(jobs.RUNNING ?? '—'), mono: true },
          { label: 'Hoàn tất', value: String(jobs.DONE ?? '—'), mono: true },
          { label: 'Lỗi, đã hết lượt thử lại', value: String(jobs.DEAD ?? '—'), mono: true },
        ],
      }),
    ];
  }

  return [];
}

