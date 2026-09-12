// Static RBAC reference shown on the Admin "Vai trò & quyền" screen.
// All three roles are peer internal users — no role inherits another's rights;
// this mirrors the per-endpoint require_roles in the backend. `members` is
// filled from the live user list by api/lists.js.

export const ROLE_PERMS = [
  {
    id: 'ANALYST',
    label: 'Analyst',
    members: '—',
    scope: 'Cảnh báo, giao dịch, vụ việc',
    privileged: 'Nhận cảnh báo · Chuyển cấp · Bỏ qua cảnh báo · Lập báo cáo STR/SAR',
    status: 'ACTIVE',
  },
  {
    id: 'COMPLIANCE_OFFICER',
    label: 'Compliance Officer',
    members: '—',
    scope: 'Cảnh báo & giao dịch (chỉ xem), vụ việc đã chuyển cấp, STR/SAR, hiệu quả quy tắc, dấu vết kiểm toán',
    privileged: 'Phê duyệt kết luận · Đóng vụ việc · Phê duyệt/trả báo cáo',
    status: 'ACTIVE',
  },
  {
    id: 'ADMIN',
    label: 'Administrator',
    members: '—',
    scope: 'Quy tắc, ngưỡng & trọng số, danh sách theo dõi, người dùng, hàng đợi, kiểm toán',
    privileged: 'Cấu hình hệ thống (KHÔNG can thiệp kết luận điều tra)',
    status: 'ACTIVE',
  },
];

