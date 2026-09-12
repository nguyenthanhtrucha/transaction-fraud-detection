// Screen configuration, ported from the design canvas DCLogic `screenConfig`.
// Pure: maps a parsed route to { title, subtitle, kind, list?, dash?, summary?,
// chips?, actions?, breadcrumb? }. No rendering here.

const S = {
  'analyst/dashboard': {
    title: 'Bảng điều khiển',
    subtitle: 'Tình trạng hàng đợi và tín hiệu đang được đánh giá trong ca trực hiện tại.',
    kind: 'placeholder',
  },
  'analyst/alerts': {
    title: 'Cảnh báo cần xử lý',
    subtitle:
      'Cảnh báo chưa có người nhận, xếp theo mức rủi ro rồi thời điểm tạo. Nhận hoặc mở vụ việc sẽ đưa cảnh báo ra khỏi danh sách này.',
    kind: 'list',
    list: 'queue',
  },
  'analyst/mywork': {
    title: 'Cảnh báo của tôi',
    subtitle: 'Các cảnh báo bạn đã nhận và đang trong quá trình xem xét.',
    kind: 'list',
    list: 'myalerts',
  },
  'analyst/transactions': {
    title: 'Tra cứu giao dịch',
    subtitle:
      'Tìm theo mã giao dịch, tài khoản, khách hàng hoặc bên đối tác. Tìm kiếm, lọc, sắp xếp và phân trang chạy phía máy chủ.',
    kind: 'list',
    list: 'transactions',
    actions: [{ label: 'Xuất', icon: 'download', variant: 'secondary' }],
  },
  'analyst/cases': {
    title: 'Danh sách vụ việc',
    subtitle: 'Vụ việc điều tra được mở từ một hoặc nhiều cảnh báo liên quan.',
    kind: 'list',
    list: 'cases',
    actions: [{ label: 'Vụ việc mới', icon: 'folder-plus', variant: 'primary' }],
  },
  'compliance/overview': {
    title: 'Tổng quan tuân thủ',
    subtitle: 'Vụ việc đã chuyển cấp, hồ sơ chờ phê duyệt và tình hình báo cáo STR/SAR.',
    kind: 'placeholder',
  },
  'compliance/cases': {
    title: 'Vụ việc đã chuyển cấp',
    subtitle: 'Vụ việc do Analyst chuyển lên, chờ xem xét và kết luận tuân thủ.',
    kind: 'list',
    list: 'cases',
  },
  'compliance/approvals': {
    title: 'Chờ phê duyệt',
    subtitle: 'Đề xuất kết luận và báo cáo cần quyết định của Compliance Officer.',
    kind: 'list',
    list: 'approvals',
  },
  'compliance/alerts': {
    title: 'Cảnh báo',
    subtitle: 'Toàn bộ cảnh báo ở mọi trạng thái, phục vụ đối chiếu khi xem xét tuân thủ.',
    kind: 'list',
    list: 'alerts',
  },
  'compliance/transactions': {
    title: 'Lịch sử giao dịch',
    subtitle: 'Tra cứu giao dịch phục vụ hồ sơ điều tra và báo cáo.',
    kind: 'list',
    list: 'transactions',
  },
  'compliance/reports': {
    title: 'Báo cáo STR / SAR',
    subtitle: 'Báo cáo giao dịch đáng ngờ lập từ vụ việc đã có kết luận: lưu nháp, trình duyệt, phê duyệt và xuất PDF.',
    kind: 'list',
    list: 'reports',
    actions: [{ label: 'Báo cáo mới', icon: 'file-text', variant: 'primary' }],
  },
  'compliance/effectiveness': {
    title: 'Hiệu quả quy tắc',
    subtitle: 'Tỉ lệ cảnh báo dẫn tới vụ việc, tỉ lệ cảnh báo sai và đóng góp của từng quy tắc.',
    kind: 'placeholder',
  },
  'compliance/audit': {
    title: 'Dấu vết kiểm toán',
    subtitle:
      'Mọi hành động nhạy cảm đều được ghi kèm lý do, thời điểm tuyệt đối và người thực hiện.',
    kind: 'list',
    list: 'audit',
  },
  'admin/overview': {
    title: 'Tổng quan quản trị',
    subtitle: 'Cấu hình phát hiện, phân quyền và tình trạng vận hành của hệ thống.',
    kind: 'placeholder',
  },
  'admin/health': {
    title: 'Tình trạng hệ thống',
    subtitle: 'Thông lượng, độ trễ đánh giá quy tắc và tình trạng dịch vụ.',
    kind: 'placeholder',
  },
  'admin/rules': {
    title: 'Quy tắc giám sát',
    subtitle:
      'Quy tắc TM và FRD đang cấu hình. Mọi thay đổi tạo phiên bản mới và ghi dấu vết kiểm toán.',
    kind: 'list',
    list: 'rules',
    actions: [{ label: 'Quy tắc mới', icon: 'sliders-horizontal', variant: 'primary' }],
  },
  'admin/threshold': {
    title: 'Ngưỡng & trọng số',
    subtitle:
      'Ngưỡng tạo cảnh báo là cấu hình hệ thống. Giao diện luôn đọc giá trị này từ cấu hình, không viết cứng.',
    kind: 'placeholder',
  },
  'admin/watchlist': {
    title: 'Danh sách theo dõi',
    subtitle: 'Khách hàng, tài khoản và bên đối tác đang theo dõi.',
    kind: 'list',
    list: 'watchlist',
    actions: [{ label: 'Thêm mục', icon: 'list-checks', variant: 'primary' }],
  },
  'admin/users': {
    title: 'Người dùng',
    subtitle: 'Tài khoản người dùng và vai trò được gán.',
    kind: 'list',
    list: 'users',
    actions: [{ label: 'Thêm người dùng', icon: 'user-plus', variant: 'primary' }],
  },
  'admin/roles': {
    title: 'Vai trò & quyền',
    subtitle:
      'Ma trận phân quyền RBAC. Administrator không có quyền can thiệp kết luận nghiệp vụ của vụ việc.',
    kind: 'list',
    list: 'roles',
  },
  'admin/alerts': {
    title: 'Cảnh báo (chỉ đọc)',
    subtitle:
      'Administrator xem cảnh báo để đối chiếu cấu hình quy tắc và ngưỡng. Hành động nghiệp vụ thuộc về Analyst và Compliance Officer.',
    kind: 'list',
    list: 'alerts',
  },
  'admin/cases': {
    title: 'Vụ việc (chỉ đọc)',
    subtitle:
      'Administrator xem vụ việc để truy vết cấu hình đã tạo ra cảnh báo liên quan. Không có quyền sửa kết luận điều tra.',
    kind: 'list',
    list: 'cases',
  },
  'admin/audit': {
    title: 'Dấu vết kiểm toán',
    subtitle: 'Nhật ký hành động toàn hệ thống, gồm cả thay đổi cấu hình.',
    kind: 'list',
    list: 'audit',
  },
};

const DASH = {
  'analyst/dashboard': 'analystDash',
  'compliance/overview': 'complianceDash',
  'compliance/effectiveness': 'effectiveness',
  'admin/overview': 'adminDash',
  'admin/health': 'health',
  'admin/threshold': 'threshold',
};

const DETAIL_KIND = {
  alerts: 'alertDetail',
  transactions: 'txnDetail',
  cases: 'caseWorkspace',
  approvals: 'caseWorkspace',
  rules: 'ruleDetail',
  reports: 'reportDetail',
  users: 'adminRecord',
  watchlist: 'adminRecord',
};

const DETAIL_SUBTITLE = {
  alertDetail:
    'Điểm rủi ro đi kèm ngưỡng đang cấu hình, các quy tắc đã khớp cùng phần đóng góp, phiên bản dùng khi đánh giá và bằng chứng liên quan.',
  txnDetail:
    'Bản ghi giao dịch nguyên trạng cùng kết quả đánh giá quy tắc đã áp dụng cho giao dịch này.',
  caseWorkspace:
    'Không gian điều tra: cảnh báo liên quan, bằng chứng có chuỗi lưu ký và toàn bộ hoạt động của vụ việc.',
  ruleDetail:
    'Trọng số, tham số JSON và trạng thái bật/tắt. Mỗi thay đổi tạo phiên bản mới và ghi dấu vết kiểm toán.',
  reportDetail: 'Nội dung báo cáo STR/SAR cùng vòng đời trình duyệt và phê duyệt.',
  adminRecord: 'Chi tiết bản ghi quản trị và các thay đổi được ghi vào dấu vết kiểm toán.',
};

// Nhãn "tạo mới" cho từng danh sách (khi route.id === 'new').
const CREATE_TITLE = {
  cases: 'Vụ việc mới',
  reports: 'Báo cáo STR / SAR mới',
  rules: 'Quy tắc giám sát mới',
  users: 'Thêm người dùng',
  watchlist: 'Thêm mục theo dõi',
};

const DETAIL_TITLE = {
  alerts: 'Cảnh báo',
  mywork: 'Cảnh báo',
  transactions: 'Giao dịch',
  cases: 'Vụ việc',
  approvals: 'Vụ việc',
  reports: 'Báo cáo STR / SAR',
  users: 'Người dùng',
  watchlist: 'Mục theo dõi',
};

// route = { roleKey, screen, id }
export function screenConfig(route) {
  // Trang thông tin tài khoản — dùng chung cho mọi vai trò.
  if (route.screen === 'profile') {
    return { title: 'Thông tin tài khoản', subtitle: '', kind: 'profile' };
  }
  const key = route.roleKey + '/' + route.screen;
  const base = S[key] || { title: 'Màn hình', subtitle: '', kind: 'placeholder' };

  if (route.id === 'new') {
    return {
      title: CREATE_TITLE[route.screen] || 'Tạo mới',
      subtitle: 'Biểu mẫu tạo bản ghi trên máy chủ hệ thống giám sát giao dịch và phát hiện gian lận.',
      kind: 'create',
      createKind: route.screen,
      breadcrumb: [{ label: base.title }, { label: 'Tạo mới' }],
    };
  }

  const dash = DASH[key];
  if (dash && !route.id) {
    return { ...base, kind: 'dash', dash, summary: dash };
  }

  if (route.id) {
    const kind = DETAIL_KIND[route.screen] || 'placeholder';
    // Rule codes (TM-01) are readable ids; everything else is a UUID in the URL,
    // so the title starts generic and AppShell swaps in the record's business
    // code (ALT-…, TXN-…, CASE-…) once the page has loaded it.
    const title = kind === 'ruleDetail' ? route.id : DETAIL_TITLE[route.screen] || base.title;
    return {
      title,
      subtitle: DETAIL_SUBTITLE[kind] || base.subtitle,
      kind,
      breadcrumb: [{ label: base.title }, { label: title, mono: kind === 'ruleDetail' }],
    };
  }

  return base;
}

