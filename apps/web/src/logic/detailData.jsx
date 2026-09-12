// Detail-screen shapers: map the backend detail payloads to the props the
import React from 'react';
import { Button, StatusBadge, RiskBadge } from '../components/index.js';
import { col } from './columns.jsx';
import { fmtDate, fmtDateTime, fmtMoney, fmtScore, riskKey } from './format.js';
import {
  auditActionLabel, channelLabel, CUSTOMER_RISK_LABEL, CUSTOMER_TYPE_LABEL, regulatoryText, txTypeLabel,
} from '../api/adapters.js';

function contributionTone(v) {
  if (v == null) return 'medium';
  if (v >= 0.5) return 'critical';
  if (v >= 0.3) return 'high';
  return 'medium';
}

// Business reading of each monitoring rule, shown to the analyst instead of the
// engine's raw signal keys: `meaning` = the pattern that was seen and why it
// matters for AML / fraud; `check` = what to verify before deciding.
export const RULE_INFO = {
  'TM-01': {
    meaning: 'Số tiền được chia để nằm ngay dưới mức phải báo cáo: tiền mặt dưới 400 triệu đồng mỗi ngày trong nhiều ngày, hoặc nhiều lệnh chuyển dưới 500 triệu đồng liên tiếp. Đây là dấu hiệu chia nhỏ giao dịch (structuring) để né nghĩa vụ báo cáo.',
    check: 'Cộng tổng các khoản sát ngưỡng; đối chiếu nguồn tiền, mục đích giao dịch và thu nhập đã khai; xem khách hàng có dùng nhiều chi nhánh hoặc nhiều tài khoản không.',
  },
  'TM-02': {
    meaning: 'Tiền vừa nhận vào gần như được chuyển đi ngay. Tài khoản có thể chỉ là trạm trung chuyển (pass-through) trong giai đoạn phân tán dòng tiền (layering).',
    check: 'Xác minh nguồn tiền vào, người nhận cuối cùng và lý do kinh tế của việc chuyển tiếp nhanh.',
  },
  'TM-03': {
    meaning: 'Tài khoản nhận tiền từ nhiều người gửi khác nhau rồi rút hoặc chuyển đi phần lớn. Đây là mô hình tài khoản gom (funnel account), thường gặp ở tài khoản thuê, mượn hoặc tài khoản nhận tiền lừa đảo.',
    check: 'Rà soát danh sách người gửi, nội dung chuyển khoản, mối quan hệ của họ với chủ tài khoản và nơi tiền được chuyển đến.',
  },
  'TM-04': {
    meaning: 'Dòng tiền đi qua một chuỗi tài khoản rồi quay về tài khoản ban đầu. Chu trình khép kín thường dùng để tạo doanh thu, giao dịch giả hoặc làm rối nguồn gốc tiền.',
    check: 'Xác định các tài khoản trong chuỗi có cùng chủ sở hữu, cùng thiết bị hoặc có quan hệ với nhau không; đối chiếu hợp đồng, hoá đơn.',
  },
  'TM-05': {
    meaning: 'Số tiền lệch mạnh so với thói quen giao dịch trước đây của khách hàng, kèm các dấu hiệu bất thường khác (thiết bị mới, IP mới, giờ khuya).',
    check: 'So sánh với lịch sử giao dịch, thu nhập và hồ sơ KYC; liên hệ khách hàng qua kênh đã đăng ký — lưu ý khả năng khách hàng bị lừa đảo giả danh.',
  },
  'TM-06': {
    meaning: 'Giao dịch gửi tới tài khoản hoặc khách hàng trong danh sách cảnh báo, hoặc truy cập từ quốc gia rủi ro cao theo FATF, kèm dấu hiệu truy cập bất thường.',
    check: 'Kiểm tra nguồn gốc mục trong danh sách theo dõi, mục đích giao dịch và quan hệ giữa khách hàng với đối tác.',
  },
  'TM-07': {
    meaning: 'Tài khoản mới mở nhưng đã có nhiều giao dịch với tổng giá trị lớn. Mô hình thường gặp ở tài khoản thuê, mua bán dùng để nhận và tẩu tán tiền.',
    check: 'Kiểm tra hồ sơ mở tài khoản (khớp dữ liệu dân cư, sinh trắc học), nghề nghiệp và nguồn các khoản tiền nhận vào; liên hệ chủ tài khoản.',
  },
  'FRD-01': {
    meaning: 'Số giao dịch trong thời gian ngắn cao bất thường từ cùng tài khoản hoặc thiết bị. Thường gặp khi tài khoản bị chiếm quyền hoặc bị dùng để rút tiền nhanh.',
    check: 'Xem chuỗi giao dịch liên tiếp và người nhận; liên hệ khách hàng qua kênh đã đăng ký để xác nhận.',
  },
  'FRD-02': {
    meaning: 'Giao dịch được thực hiện từ thiết bị chưa từng dùng, đi kèm dấu hiệu khác như IP mới hoặc xác thực bất thường.',
    check: 'Xác minh khách hàng có đổi thiết bị không; xem lịch sử đăng nhập, các lần nhập OTP và xác thực sinh trắc học.',
  },
  'FRD-03': {
    meaning: 'Truy cập từ địa chỉ IP hoặc quốc gia lạ, đi kèm dấu hiệu rủi ro khác.',
    check: 'Kiểm tra vị trí IP, khả năng dùng VPN/proxy và thói quen truy cập của khách hàng.',
  },
  'FRD-04': {
    meaning: 'Nhiều dấu hiệu chiếm đoạt tài khoản (account takeover) xuất hiện cùng lúc: thiết bị hoặc IP mới, xác thực bất thường, số tiền cao bất thường.',
    check: 'Ưu tiên liên hệ khách hàng qua kênh đã đăng ký; cân nhắc tạm khoá giao dịch trong khi xác minh.',
  },
  'FRD-05': {
    meaning: 'Cùng một thiết bị được dùng để giao dịch cho nhiều khách hàng khác nhau — dấu hiệu tài khoản bị thuê, mua bán hoặc do một nhóm điều khiển.',
    check: 'Xác định quan hệ giữa các chủ tài khoản dùng chung thiết bị (gia đình hay không), lịch sử đăng ký thiết bị và dòng tiền giữa các tài khoản.',
  },
};

const SIGNAL_TEXT = {
  new_device: 'Thiết bị mới, chưa từng dùng',
  new_ip: 'Địa chỉ IP mới',
  unusual_hour: 'Giao dịch vào giờ bất thường',
  auth_signal: 'Xác thực bất thường (OTP sai, đăng nhập không tin cậy)',
  watchlisted_ip: 'IP nằm trong danh sách theo dõi',
  watchlisted_country: 'Quốc gia nằm trong danh sách theo dõi',
  abnormally_high_amount: 'Số tiền cao bất thường so với lịch sử',
};

// Keys the engine keeps for audit/replay — not something an analyst decides on.
const HIDDEN_KEYS = new Set(['parameters', 'auth_configuration', 'scoring']);

const pctText = (v) => `${Math.round(Number(v) * 100)}%`;
const listText = (arr) => arr.map((s) => SIGNAL_TEXT[s] || s).join('; ');

// matched_signals → [{ label, value }] in plain Vietnamese.
function humanSignals(matched, currency) {
  if (!matched || typeof matched !== 'object') return [];
  const out = [];
  const add = (label, value) => out.push({ label, value });
  for (const [key, value] of Object.entries(matched)) {
    if (HIDDEN_KEYS.has(key) || value == null || value === false) continue;
    switch (key) {
      case 'structuring_channel':
        add('Hình thức', value === 'CASH' ? 'Tiền mặt (cộng dồn theo ngày)' : 'Chuyển tiền điện tử (từng lệnh)');
        break;
      case 'near_threshold_days': add('Số ngày có tổng tiền mặt sát ngưỡng', `${value} ngày`); break;
      case 'day_total': add('Tổng tiền mặt trong ngày', fmtMoney(value, currency)); break;
      case 'threshold': add('Mức phải báo cáo', fmtMoney(value, currency)); break;
      case 'band_floor': add('Dải sát ngưỡng từ', fmtMoney(value, currency)); break;
      case 'near_threshold_count': add('Số lệnh sát ngưỡng', `${value} lệnh`); break;
      case 'window_days': add('Cửa sổ theo dõi', `${value} ngày`); break;
      case 'window_hours': add('Cửa sổ theo dõi', `${value} giờ`); break;
      case 'deviation_std': add('Mức lệch so với thói quen giao dịch', `${Number(value).toFixed(1)} lần độ lệch chuẩn`); break;
      case 'extra_signals':
      case 'ato_signals':
        if (Array.isArray(value) && value.length) add('Dấu hiệu đi kèm', listText(value));
        break;
      case 'outbound_total': add('Tổng tiền chuyển ra', fmtMoney(value, currency)); break;
      case 'inbound_total': add('Tổng tiền nhận vào', fmtMoney(value, currency)); break;
      case 'ratio':
      case 'exit_ratio':
        add('Tỉ lệ tiền chuyển đi so với tiền nhận vào', pctText(value));
        break;
      case 'distinct_senders': add('Số người gửi khác nhau', `${value} người`); break;
      case 'cycle_path':
        if (Array.isArray(value)) add('Chu trình chuyển tiền', `${Math.max(1, value.length - 1)} bước chuyển, quay về tài khoản nguồn`);
        break;
      case 'cycle_amounts':
        if (Array.isArray(value)) add('Số tiền qua từng chặng', value.map((a) => fmtMoney(a, currency)).join(' → '));
        break;
      case 'value_ratio': add('Mức giữ giá trị qua các chặng', pctText(value)); break;
      case 'count_by_account': add('Giao dịch từ cùng tài khoản trong thời gian ngắn', `${value} giao dịch`); break;
      case 'count_by_device': add('Giao dịch từ cùng thiết bị trong thời gian ngắn', `${value} giao dịch`); break;
      case 'account_number': add('Tài khoản', value); break;
      case 'account_age_days': add('Tài khoản mở được', `${value} ngày`); break;
      case 'window_count': add('Số giao dịch trong cửa sổ', `${value} giao dịch`); break;
      case 'window_total': add('Tổng giá trị trong cửa sổ', fmtMoney(value, currency)); break;
      case 'device_customer_count': add('Số khách hàng dùng chung thiết bị', `${value} khách hàng`); break;
      case 'watchlisted_destination': add('Đối tác nhận tiền', 'Trong danh sách theo dõi'); break;
      case 'watchlisted_country': add('Quốc gia truy cập', 'Trong danh sách theo dõi'); break;
      case 'auth_signal_score': add('Mức rủi ro xác thực', pctText(value)); break;
      case 'auth_event_ids':
        if (Array.isArray(value)) add('Sự kiện xác thực liên quan', `${value.length} sự kiện`);
        break;
      default:
        if (typeof value !== 'object') add(key.replace(/_/g, ' '), String(value));
    }
  }
  return out;
}

const GROUP_LABEL = { TM: 'Giám sát giao dịch', FRD: 'Phát hiện gian lận', WL: 'Khớp danh sách theo dõi' };

// Group weight the backend applied to this rule (matched_signals.scoring); shown
// only when it actually changed the rule's contribution.
function groupSignal(scoring) {
  const factor = Number(scoring?.group_weight);
  if (!scoring || !Number.isFinite(factor) || factor === 1) return [];
  return [{ label: 'Hệ số nhóm', value: `×${factor.toFixed(2)} · ${GROUP_LABEL[scoring.group] || scoring.group}` }];
}

// One matched-rule record → RuleMatchCard props.
function ruleCard(m, { currency, transactionId, roleKey, go }) {
  const weight = Number(m.contribution) || 0;
  const info = RULE_INFO[m.rule_code] || {};
  return {
    ruleId: m.rule_code,
    name: m.rule_name || m.rule_code,
    version: m.rule_version != null ? `v${m.rule_version}` : undefined,
    contribution: weight,
    contributionLabel: pctText(weight),
    tone: contributionTone(weight),
    observed: info.meaning || m.reason || '',
    check: info.check || '',
    signals: [...humanSignals(m.matched_signals, currency), ...groupSignal(m.matched_signals?.scoring)],
    evidence: transactionId ? [{ id: transactionId, label: 'Giao dịch kích hoạt' }] : [],
    defaultOpen: false,
    onOpenEvidence: (ev) => go(`/app/${roleKey}/transactions/${ev.id}`),
  };
}

function customerDefsFrom(cus, fallback = {}) {
  return [
    { label: 'Khách hàng', value: cus.full_name || fallback.customer_name || '—' },
    { label: 'Mã khách hàng', value: cus.customer_code || fallback.customer_code || '—', mono: true },
    { label: 'Phân loại', value: CUSTOMER_TYPE_LABEL[cus.customer_type] || '—' },
    { label: 'Nghề nghiệp / ngành', value: cus.occupation || '—' },
    { label: 'Tỉnh/thành', value: cus.province_name || '—' },
    { label: 'Mức rủi ro KH', value: CUSTOMER_RISK_LABEL[cus.risk_level] || '—' },
    { label: 'KYC', value: cus.kyc_verified ? 'Đã xác minh' : 'Chưa xác minh' },
  ];
}

const TIMELINE_ICON = {
  ACKNOWLEDGE_ALERT: 'hand',
  DISMISS_ALERT: 'circle-slash',
  OPEN_CASE: 'folder-plus',
  LINK_ALERT_CASE: 'folder-plus',
  TRANSITION_CASE: 'git-commit-horizontal',
};

export function alertDetailData({ data, roleKey, go }) {
  if (!data) return null;
  const score = fmtScore(data.risk_score);
  const rules = data.matched_rules || [];
  const tx = data.transaction || {};
  const cus = data.customer || {};
  const multiplier = data.customer_risk_multiplier;

  return {
    score,
    // Level as stored at scoring time (bands may have changed since).
    level: data.risk_level ? riskKey(data.risk_level) : undefined,
    scoreMeta: `Đánh giá lúc ${fmtDateTime(data.scored_at || data.created_at)}`,
    ruleMeta: `${rules.length} quy tắc khớp`,
    status: data.status,
    caseId: data.case_id,
    caseCode: data.case_code,
    rules: rules.map((m) => ruleCard(m, { currency: tx.currency, transactionId: data.transaction_id, roleKey, go })),
    signals: [
      { label: 'Kênh', value: channelLabel(tx.channel) },
      { label: 'Quốc gia IP', value: tx.ip_country_code || '—' },
      { label: 'Địa chỉ IP', value: tx.ip_address || '—' },
      { label: 'Nghĩa vụ báo cáo', value: regulatoryText(tx.regulatory_flags) },
      { label: 'Hệ số rủi ro khách hàng', value: multiplier != null ? `×${Number(multiplier).toFixed(2)}` : '—' },
    ],
    txnAction: data.transaction_id ? (
      <Button
        size="sm"
        variant="secondary"
        icon="arrow-up-right"
        onClick={() => go(`/app/${roleKey}/transactions/${data.transaction_id}`)}
      >
        Mở
      </Button>
    ) : null,
    txnDefs: [
      { label: 'Mã giao dịch', value: tx.transaction_ref || '—', mono: true },
      { label: 'Thời điểm', value: fmtDateTime(tx.occurred_at), mono: true },
      { label: 'Số tiền', value: fmtMoney(tx.amount, tx.currency), mono: true },
      { label: 'Loại', value: txTypeLabel(tx.transaction_type) },
      { label: 'Nội dung', value: tx.description || '—' },
      { label: 'Tài khoản nguồn', value: tx.source_account || '—', mono: true },
      { label: 'Tài khoản nhận', value: tx.destination_account || '—', mono: true },
      { label: 'Bên đối tác', value: data.counterparty_name || '—' },
      { label: 'Trạng thái', value: <StatusBadge status={tx.status || 'FLAGGED'} domain="transaction" size="sm" /> },
    ],
    customerDefs: customerDefsFrom(cus, data),
    timeline: (data.timeline || []).map((t) => ({
      title: auditActionLabel(t.action),
      timestamp: fmtDateTime(t.created_at),
      actor: t.actor_username || 'system',
      role: '',
      icon: TIMELINE_ICON[t.action] || 'dot',
      tone: t.action === 'DISMISS_ALERT' ? 'warning' : 'neutral',
      body: t.reason || '',
    })),
  };
}

export function txnDetailData({ data, roleKey, go }) {
  if (!data) return null;
  const score = fmtScore(data.risk_score);
  const evalr = data.rule_evaluation || {};
  const rules = evalr.matched_rules || [];
  const src = data.source || {};
  const cus = data.customer || {};
  const device = data.device;

  return {
    score,
    level: data.risk_level ? riskKey(data.risk_level) : undefined,
    ruleMeta: `${rules.length} quy tắc khớp`,
    txnMeta: 'Bản ghi nguyên trạng · không chỉnh sửa được',
    rules: rules.map((m) => ruleCard(m, { currency: data.currency, transactionId: null, roleKey, go })),
    txnDefs: [
      { label: 'Mã giao dịch', value: data.transaction_ref, mono: true },
      { label: 'Mã tham chiếu nguồn', value: data.idempotency_key, mono: true },
      { label: 'Thời điểm', value: fmtDateTime(data.occurred_at), mono: true },
      { label: 'Tiếp nhận lúc', value: fmtDateTime(data.received_at), mono: true },
      { label: 'Số tiền', value: fmtMoney(data.amount, data.currency), mono: true },
      { label: 'Loại', value: txTypeLabel(data.transaction_type) },
      { label: 'Kênh', value: channelLabel(data.channel) },
      { label: 'Nội dung', value: data.description || '—' },
      { label: 'Tài khoản nguồn', value: src.account_number || '—', mono: true },
      { label: 'Tài khoản nhận', value: data.destination?.account_number || '—', mono: true },
      { label: 'Thiết bị', value: device ? `${device.device_type === 'WEB' ? 'Trình duyệt' : 'Điện thoại'} · ${device.os_name || '—'}` : '—' },
      { label: 'Địa chỉ IP', value: data.ip_address ? `${data.ip_address}${data.ip_country_code ? ` · ${data.ip_country_code}` : ''}` : '—', mono: true },
      { label: 'Nghĩa vụ báo cáo', value: regulatoryText(data.regulatory_flags) },
      { label: 'Trạng thái', value: <StatusBadge status={data.status} domain="transaction" size="sm" /> },
    ],
    customerDefs: [
      ...customerDefsFrom(cus),
      { label: 'Khách hàng từ', value: fmtDate(cus.onboarded_at), mono: true },
    ],
    relatedColumns: [
      col('code', 'Mã giao dịch', { mono: true, width: 196 }),
      col('timestamp', 'Thời điểm', { mono: true, width: 160 }),
      col('amount', 'Số tiền', { mono: true }),
      col('status', 'Trạng thái', { width: 120, render: (x) => <StatusBadge status={x.status} domain="transaction" size="sm" /> }),
    ],
    relatedRows: (data.related_transactions || []).map((t) => ({
      id: t.transaction_id,
      code: t.transaction_ref,
      timestamp: fmtDateTime(t.occurred_at),
      amount: fmtMoney(t.amount, t.currency),
      status: t.status,
    })),
    onRelatedClick: (row) => go(`/app/${roleKey}/transactions/${row.id}`),
    alertColumns: [
      col('code', 'Cảnh báo', { mono: true, width: 170 }),
      col('level', 'Rủi ro', { width: 130, render: (x) => <RiskBadge level={x.level} size="sm" variant="dot" /> }),
      col('status', 'Trạng thái', { render: (x) => <StatusBadge status={x.status} domain="alert" size="sm" /> }),
    ],
    alertRows: (data.related_alerts || []).map((a) => ({
      id: a.alert_id,
      code: a.alert_code,
      severity: a.severity,
      level: riskKey(a.severity),
      status: a.status,
    })),
    onAlertClick: (row) => go(`/app/${roleKey}/alerts/${row.id}`),
    timeline: [
      {
        title: data.status === 'FLAGGED' ? 'Chuyển trạng thái Gắn cờ' : `Trạng thái ${data.status}`,
        timestamp: fmtDateTime(data.scored_at || data.received_at),
        actor: 'system',
        role: 'Hệ thống giám sát',
        icon: 'flag',
        tone: data.status === 'FLAGGED' ? 'warning' : 'neutral',
        body: score != null ? `Điểm rủi ro ${score}.` : '',
      },
      {
        title: 'Đánh giá quy tắc',
        timestamp: fmtDateTime(data.scored_at),
        actor: 'system',
        role: 'Hệ thống quy tắc',
        icon: 'git-commit-horizontal',
        tone: 'neutral',
        body: `${rules.length} quy tắc khớp.`,
      },
      {
        title: 'Giao dịch được ghi nhận',
        timestamp: fmtDateTime(data.received_at),
        actor: 'system',
        role: 'Thu nhận dữ liệu',
        icon: 'arrow-left-right',
        tone: 'neutral',
      },
    ],
  };
}

