// List-screen presentation config: the DataTable columns + FilterBar for each
// list screen. Data itself comes from src/api/lists.js (loadList) — never mock.
import { col, cells } from './columns.jsx';

// kind → { search, views, filters, columns, onRow, serverPaginated }
export function listConfig(kind, { threshold, roleKey, go }) {
  const c = cells(threshold);

  // Risk-level segments shared by the alert lists; counts come from the API.
  const riskViews = [
    { id: 'all', label: 'Tất cả' },
    { id: 'critical', label: 'Nghiêm trọng' },
    { id: 'high', label: 'Cao' },
    { id: 'medium', label: 'Trung bình' },
    { id: 'low', label: 'Thấp' },
  ];
  // Alert-table columns carry no fixed width here; each list assigns percentage
  // widths that sum to 100% so no single column (customer) swallows the row.
  const alertCol = {
    id: col('code', 'Mã cảnh báo', { mono: true }),
    level: col('level', 'Rủi ro', { render: (x) => c.risk(x.level) }),
    score: col('score', 'Điểm', { align: 'center', render: (x) => c.score(x.score) }),
    customer: col('customer', 'Khách hàng', { wrap: true }),
    amount: col('amount', 'Số tiền', { align: 'right', mono: true }),
    rules: col('rules', 'Quy tắc', { align: 'center', mono: true }),
    status: col('status', 'Trạng thái', { render: (x) => c.status(x.status, 'alert') }),
    assignee: col('assignee', 'Người xử lý', { mono: true }),
    created: col('created', 'Tạo lúc', { mono: true }),
    sla: col('sla', 'Hạn xử lý', { render: (x) => c.sla(x.sla) }),
  };
  const sized = (cols, widths) => cols.map((cl, i) => ({ ...cl, width: widths[i] }));
  const openAlert = (row) => go(`/app/${roleKey}/alerts/${row.id}`);

  const map = {
    // Analyst work queue: only alerts nobody has picked up yet (OPEN). Once an
    // alert is claimed it leaves the queue and lives in "Cảnh báo của tôi".
    queue: {
      search: 'Mã cảnh báo, khách hàng, tài khoản',
      views: riskViews,
      filters: [],
      columns: sized(
        [alertCol.id, alertCol.level, alertCol.score, alertCol.customer,
          alertCol.amount, alertCol.rules, alertCol.created, alertCol.sla],
        ['10%', '13%', '8%', '18%', '16%', '8%', '16%', '11%'],
      ),
      onRow: openAlert,
    },

    myalerts: {
      search: 'Mã cảnh báo, khách hàng, tài khoản',
      views: [
        { id: 'active', label: 'Đang xem xét' },
        { id: 'escalated', label: 'Đã chuyển điều tra' },
        { id: 'dismissed', label: 'Đã đóng – không rủi ro' },
      ],
      filters: [
        {
          key: 'level',
          options: [
            { value: 'all', label: 'Mọi mức rủi ro' },
            { value: 'critical', label: 'Nghiêm trọng' },
            { value: 'high', label: 'Cao' },
            { value: 'medium', label: 'Trung bình' },
            { value: 'low', label: 'Thấp' },
          ],
        },
      ],
      columns: sized(
        [alertCol.id, alertCol.level, alertCol.score, alertCol.customer,
          alertCol.amount, alertCol.status, alertCol.sla],
        ['11%', '14%', '9%', '20%', '17%', '16%', '13%'],
      ),
      onRow: openAlert,
    },

    // Compliance / Admin reconciliation list — every status.
    alerts: {
      search: 'Mã cảnh báo, khách hàng, tài khoản',
      views: riskViews,
      filters: [
        {
          key: 'status',
          options: [
            { value: 'all', label: 'Mọi trạng thái' },
            { value: 'OPEN', label: 'Chưa nhận' },
            { value: 'IN_REVIEW', label: 'Đang xem xét' },
            { value: 'ESCALATED', label: 'Đã chuyển điều tra' },
            { value: 'DISMISSED', label: 'Đã đóng – không rủi ro' },
            { value: 'CLOSED', label: 'Đã kết thúc điều tra' },
          ],
        },
      ],
      columns: sized(
        [alertCol.id, alertCol.level, alertCol.score, alertCol.customer,
          alertCol.amount, alertCol.status, alertCol.assignee, alertCol.sla],
        ['10%', '13%', '8%', '18%', '16%', '14%', '11%', '10%'],
      ),
      onRow: openAlert,
    },

    transactions: {
      serverPaginated: true,
      search: 'Mã giao dịch, số tài khoản, mã hoặc tên khách hàng',
      views: [
        { id: 'flagged', label: 'Gắn cờ' },
        { id: 'all', label: 'Tất cả giao dịch' },
      ],
      filters: [
        {
          key: 'status',
          options: [
            { value: 'all', label: 'Mọi trạng thái' },
            { value: 'FLAGGED', label: 'Gắn cờ' },
            { value: 'APPROVED', label: 'Đã phê duyệt' },
            { value: 'PENDING', label: 'Chờ xử lý' },
            { value: 'PROCESSING', label: 'Đang xử lý' },
          ],
        },
        {
          key: 'window',
          options: [
            { value: 'all', label: 'Mọi thời điểm' },
            { value: '24h', label: '24 giờ gần nhất' },
            { value: '7d', label: '7 ngày' },
            { value: '30d', label: '30 ngày' },
            { value: '90d', label: '90 ngày' },
          ],
        },
      ],
      columns: [
        col('code', 'Mã giao dịch', { mono: true, width: 196 }),
        col('timestamp', 'Thời điểm', { mono: true, width: 168 }),
        col('customer', 'Khách hàng', { wrap: true }),
        col('counterparty', 'Bên đối tác', { wrap: true }),
        col('amount', 'Số tiền', { align: 'right', mono: true, width: 150 }),
        col('type', 'Loại', { width: 150 }),
        col('score', 'Điểm', { width: 72, align: 'right', render: (x) => c.score(x.score) }),
        col('status', 'Trạng thái', { width: 128, render: (x) => c.status(x.status, 'transaction') }),
      ],
      onRow: (row) => go(`/app/${roleKey}/transactions/${row.id}`),
    },

    cases: {
      search: 'Mã vụ việc, khách hàng',
      // Analyst: vụ việc của mình. Compliance: chỉ vụ việc đã chuyển cấp (chờ
      // phê duyệt, hoặc đã đóng) — đang xử lý / đang điều tra là việc của Analyst.
      // Admin: toàn bộ (chỉ đọc).
      views: {
        analyst: [
          { id: 'mine', label: 'Vụ việc của tôi' },
          { id: 'escalated', label: 'Chờ phê duyệt' },
        ],
        compliance: [
          { id: 'escalated', label: 'Chờ phê duyệt' },
          { id: 'closed', label: 'Đã đóng' },
        ],
      }[roleKey] || [
        { id: 'all', label: 'Tất cả vụ việc' },
        { id: 'escalated', label: 'Chờ phê duyệt' },
      ],
      filters: roleKey === 'compliance' ? [] : [
        {
          key: 'status',
          options: [
            { value: 'all', label: 'Mọi trạng thái' },
            { value: 'OPEN', label: 'Đang xử lý' },
            { value: 'INVESTIGATING', label: 'Đang điều tra' },
            { value: 'PENDING_APPROVAL', label: 'Chờ phê duyệt' },
            { value: 'CLOSED', label: 'Đã đóng' },
          ],
        },
      ],
      columns: [
        col('code', 'Mã vụ việc', { mono: true, width: 160 }),
        col('title', 'Nội dung', { wrap: true }),
        col('level', 'Rủi ro', { width: 120, render: (x) => c.risk(x.level) }),
        col('status', 'Trạng thái', { width: 160, render: (x) => c.status(x.status, 'case') }),
        col('owner', 'Phụ trách', { mono: true, width: 128 }),
        col('sla', 'Hạn xử lý', { width: 120, render: (x) => c.sla(x.sla, '72h điều tra') }),
      ],
      onRow: (row) => go(`/app/${roleKey}/cases/${row.id}`),
    },

    approvals: {
      search: 'Mã vụ việc, báo cáo',
      views: [{ id: 'pending', label: 'Chờ phê duyệt' }],
      filters: [],
      columns: [
        col('code', 'Mã', { mono: true, width: 160 }),
        // Both kinds wait for the same decision; the type column tells them apart.
        col('kindLabel', 'Loại', { width: 150 }),
        col('title', 'Nội dung', { wrap: true }),
        col('outcome', 'Đề xuất', { wrap: true }),
        col('requested', 'Người gửi', { mono: true, width: 120 }),
        col('requestedAt', 'Gửi lúc', { mono: true, width: 168 }),
        col('status', 'Trạng thái', { width: 160, render: (x) => c.status(x.status, 'case') }),
        col('sla', 'Hạn xử lý', { width: 120, render: (x) => c.sla(x.sla, '48h xem xét') }),
      ],
      onRow: (row) =>
        go(row.kind === 'case' ? `/app/${roleKey}/cases/${row.id}` : `/app/${roleKey}/reports/${row.id}`),
    },

    reports: {
      search: 'Mã báo cáo, đối tượng',
      views: [{ id: 'all', label: 'Tất cả báo cáo' }],
      filters: [
        {
          key: 'status',
          options: [
            { value: 'all', label: 'Mọi trạng thái' },
            { value: 'DRAFT', label: 'Bản nháp' },
            { value: 'SUBMITTED', label: 'Chờ phê duyệt' },
            { value: 'APPROVED', label: 'Đã phê duyệt' },
          ],
        },
      ],
      columns: [
        col('code', 'Mã báo cáo', { mono: true, width: 150 }),
        col('subject', 'Đối tượng', { wrap: true }),
        col('caseCode', 'Vụ việc', { mono: true, width: 160 }),
        col('status', 'Trạng thái', { width: 148, render: (x) => c.status(x.status, 'report') }),
        col('author', 'Người lập', { mono: true, width: 120 }),
        col('updated', 'Cập nhật', { mono: true, width: 168 }),
      ],
      onRow: (row) => go(`/app/${roleKey}/reports/${row.id}`),
    },

    audit: {
      serverPaginated: true,
      search: 'Người thực hiện, đối tượng, hành động',
      views: [{ id: 'all', label: 'Toàn bộ' }],
      filters: [
        {
          key: 'role',
          options: [
            { value: 'all', label: 'Mọi vai trò' },
            { value: 'ANALYST', label: 'Analyst' },
            { value: 'COMPLIANCE_OFFICER', label: 'Compliance Officer' },
            { value: 'ADMIN', label: 'Administrator' },
          ],
        },
      ],
      columns: [
        col('timestamp', 'Thời điểm', { mono: true, width: 168 }),
        col('actor', 'Người thực hiện', { mono: true, width: 128 }),
        col('role', 'Vai trò', { width: 168, render: (x) => (x.role && x.role !== '—' ? c.role(x.role) : '—') }),
        col('action', 'Hành động', { wrap: true }),
        col('target', 'Đối tượng', { mono: true, width: 180 }),
        col('reason', 'Lý do', { wrap: true, muted: true }),
      ],
      onRow: null,
    },

    rules: {
      search: 'Mã quy tắc, tên quy tắc',
      views: [
        { id: 'all', label: 'Tất cả quy tắc' },
        { id: 'active', label: 'Đang bật' },
      ],
      filters: [
        {
          key: 'group',
          options: [
            { value: 'all', label: 'Mọi nhóm' },
            { value: 'TM', label: 'Giám sát giao dịch' },
            { value: 'FRD', label: 'Phát hiện gian lận' },
            { value: 'AUTH_SIGNAL', label: 'Tín hiệu xác thực' },
          ],
        },
      ],
      columns: [
        col('id', 'Quy tắc', { mono: true, width: 130, align: 'left' }),
        col('name', 'Tên quy tắc', { wrap: true, align: 'left' }),
        col('group', 'Nhóm', { mono: true, width: 96 }),
        col('version', 'Phiên bản', { width: 108, render: (x) => c.version(x.versionNum) }),
        col('weight', 'Trọng số', { align: 'right', mono: true, width: 100 }),
        col('status', 'Trạng thái', { width: 124, render: (x) => c.status(x.status) }),
      ],
      onRow: (row) => go(`/app/${roleKey}/rules/${row.id}`),
    },

    watchlist: {
      search: 'Thực thể',
      views: [
        { id: 'all', label: 'Tất cả mục' },
        { id: 'active', label: 'Đang theo dõi' },
      ],
      filters: [
        {
          key: 'type',
          options: [
            { value: 'all', label: 'Mọi loại' },
            { value: 'customer', label: 'Khách hàng' },
            { value: 'account', label: 'Tài khoản' },
            { value: 'device', label: 'Thiết bị' },
            { value: 'ip', label: 'Địa chỉ IP' },
            { value: 'country', label: 'Quốc gia' },
          ],
        },
      ],
      columns: [
        col('code', 'Mã', { mono: true, width: 110 }),
        col('entity', 'Thực thể', { wrap: true }),
        col('type', 'Loại', { width: 132 }),
        col('sourceLabel', 'Nguồn', { width: 150 }),
        col('reason', 'Lý do', { wrap: true, muted: true }),
        col('added', 'Thêm lúc', { mono: true, width: 168 }),
        col('status', 'Trạng thái', { width: 124, render: (x) => c.status(x.status) }),
      ],
      onRow: (row) => go(`/app/${roleKey}/watchlist/${row.id}`),
    },

    users: {
      search: 'Tên, tên đăng nhập, email',
      views: [
        { id: 'all', label: 'Tất cả' },
        { id: 'active', label: 'Đang hoạt động' },
      ],
      filters: [
        {
          key: 'role',
          options: [
            { value: 'all', label: 'Mọi vai trò' },
            { value: 'ANALYST', label: 'Analyst' },
            { value: 'COMPLIANCE_OFFICER', label: 'Compliance Officer' },
            { value: 'ADMIN', label: 'Administrator' },
          ],
        },
      ],
      columns: [
        // Left-aligned, except the role badge column which stays centred.
        col('name', 'Họ tên', { wrap: true, align: 'left' }),
        col('user', 'Tên đăng nhập', { mono: true, width: 150, align: 'left' }),
        col('email', 'Email', { wrap: true, align: 'left' }),
        col('role', 'Vai trò', { width: 190, render: (x) => c.role(x.role) }),
        col('status', 'Trạng thái', { width: 130, align: 'left', render: (x) => c.status(x.status) }),
      ],
      onRow: (row) => go(`/app/${roleKey}/users/${row.id}`),
    },

    roles: {
      search: 'Vai trò',
      views: [{ id: 'all', label: 'Tất cả vai trò' }],
      filters: [],
      columns: [
        // Proportional widths; privileges render as wrapping pills instead of one long "·" line.
        col('label', 'Vai trò', { width: '17%', align: 'left', render: (x) => c.role(x.id) }),
        col('members', 'Thành viên', { mono: true, width: '9%' }),
        col('scope', 'Phạm vi dữ liệu', { wrap: true, align: 'left', width: '32%' }),
        col('privileged', 'Quyền nhạy cảm', {
          wrap: true,
          align: 'left',
          width: '30%',
          render: (x) => (
            <span style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {String(x.privileged || '').split(' · ').filter(Boolean).map((p) => (
                <span
                  key={p}
                  style={{
                    padding: '4px 10px',
                    borderRadius: 999,
                    background: 'var(--surface-sunken)',
                    border: '1px solid var(--border-subtle)',
                    font: '500 12.5px/1.35 var(--font-sans)',
                    color: 'var(--text-secondary)',
                  }}
                >
                  {p}
                </span>
              ))}
            </span>
          ),
        }),
        col('status', 'Trạng thái', { width: '12%', render: (x) => c.status(x.status) }),
      ],
      onRow: null,
    },
  };

  return map[kind] || { search: '', views: [], filters: [], columns: [], onRow: null };
}

