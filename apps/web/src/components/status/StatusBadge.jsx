// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Badge } from './Badge';

// Nhãn tiếng Việt ánh xạ 1:1 với state code của backend (§18).
// Không tự tạo vocabulary mới (New / Done / Archived).
const MAP = {
  // Transaction
  PENDING: ['neutral', 'Chờ xử lý', 'clock'],
  PROCESSING: ['accent', 'Đang xử lý', 'loader'],
  FLAGGED: ['warning', 'Gắn cờ', 'flag'],
  // Alert
  OPEN: ['accent', 'Mở', 'circle-dot'],
  IN_REVIEW: ['warning', 'Đang xem xét', 'eye'],
  ESCALATED: ['danger', 'Đã chuyển cấp', 'arrow-up-right'],
  DISMISSED: ['neutral', 'Đã bỏ qua', 'circle-x'],
  CLOSED: ['neutral', 'Đã đóng', 'archive'],
  // Case
  INVESTIGATING: ['warning', 'Đang điều tra', 'search'],
  PENDING_APPROVAL: ['purple', 'Chờ phê duyệt', 'user-check'],
  // STR/SAR
  DRAFT: ['neutral', 'Bản nháp', 'file-pen'],
  // Báo cáo đã trình và đang chờ Compliance duyệt — cùng nhãn với vụ việc chờ duyệt.
  SUBMITTED: ['purple', 'Chờ phê duyệt', 'send'],
  APPROVED: ['success', 'Đã phê duyệt', 'badge-check'],
  // Rule / user / watchlist
  ACTIVE: ['success', 'Hoạt động', 'circle-check'],
  DISABLED: ['neutral', 'Vô hiệu', 'circle-slash']
};
const DOMAIN_LABEL = {
  transaction: {
    APPROVED: 'Đã thông qua'
  },
  // Nhãn cảnh báo theo "kết quả xử lý". CLOSED (vụ việc đã kết luận) tách hẳn khỏi
  // DISMISSED để không nhầm với "Đã đóng – không rủi ro".
  alert: {
    // OPEN = chưa có người nhận (chưa ai xử lý), khác với "đang xử lý".
    OPEN: 'Chưa nhận',
    ESCALATED: 'Đã chuyển điều tra',
    DISMISSED: 'Đã đóng – không rủi ro',
    CLOSED: 'Đã kết thúc điều tra'
  },
  // Vụ việc OPEN đã có người phụ trách và đang tính hạn xử lý → "Đang xử lý".
  case: {
    OPEN: 'Đang xử lý'
  }
};
function normalise(status) {
  return String(status || '').trim().toUpperCase().replace(/[\s-]+/g, '_');
}
function StatusBadge({
  status,
  domain,
  size = 'md',
  showIcon = true,
  children,
  style
}) {
  const key = normalise(status);
  const entry = MAP[key];
  const tone = entry ? entry[0] : 'neutral';
  const icon = entry ? entry[2] : 'circle';
  const label = domain && DOMAIN_LABEL[domain] && DOMAIN_LABEL[domain][key] || (entry ? entry[1] : status);
  return /*#__PURE__*/React.createElement(Badge, {
    tone: tone,
    size: size,
    icon: showIcon ? icon : undefined,
    style: style
  }, children || label);
}

export { StatusBadge, MAP as STATUS_MAP };

