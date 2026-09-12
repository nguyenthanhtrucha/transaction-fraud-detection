import React, { useState } from 'react';
import {
  Panel, Input, Textarea, Switch, Button, InlineAlert, Skeleton, ErrorState, Icon,
} from '../components/index.js';
import { useAsync } from '../hooks/useAsync.js';
import { listRules, updateRule } from '../api/endpoints.js';
import { RULE_INFO } from '../logic/detailData.jsx';

// Rule detail — built to be scanned: a header with the rule's identity and weight,
// three cards (what it is · when it fires · what to check) with the thresholds
// highlighted, a tile per parameter, then the admin editor.

const GROUP = {
  TM: { label: 'Giám sát giao dịch', color: 'blue', icon: 'arrow-left-right' },
  FRD: { label: 'Phát hiện gian lận', color: 'purple', icon: 'shield-alert' },
  AUTH_SIGNAL: { label: 'Tín hiệu xác thực', color: 'amber', icon: 'key-round' },
};

const num = (v) => Number(v).toLocaleString('vi-VN');
const pct = (v) => `${Math.round(Number(v) * 100)}%`;
const mix = (color, p, base = 'transparent') => `color-mix(in srgb, ${color} ${p}%, ${base})`;
const tile = (name) => `var(--tile-${name})`;

// Plain-language parameter names + formatting; the icon follows the parameter kind.
const PARAM_INFO = {
  W_hours: ['Cửa sổ theo dõi', (v) => `${v} giờ`],
  W_minutes: ['Cửa sổ theo dõi', (v) => `${v} phút`],
  W_days: ['Cửa sổ theo dõi', (v) => `${v} ngày`],
  T_cash_amount: ['Mức báo cáo tiền mặt / ngày', (v) => `${num(v)} VND`],
  T_eft_amount: ['Mức báo cáo chuyển tiền điện tử', (v) => `${num(v)} VND`],
  R_near_ratio: ['Dải sát ngưỡng từ', pct],
  N_days: ['Số ngày sát ngưỡng tối thiểu', (v) => `${v} ngày`],
  N_count: ['Số giao dịch tối thiểu', (v) => `${v} giao dịch`],
  R_ratio: ['Tỉ lệ tiền chuyển đi', pct],
  R_max_ratio: ['Tỉ lệ chuyển đi tối đa', pct],
  T_min_amount: ['Mức tiền tối thiểu được xét', (v) => `${num(v)} VND`],
  R_value_ratio: ['Giữ giá trị qua các chặng', (v) => `từ ${pct(v)}`],
  N_account_age_days: ['Tài khoản được coi là mới', (v) => `≤ ${v} ngày`],
  T_volume_amount: ['Tổng giá trị tối thiểu', (v) => `${num(v)} VND`],
  N_customers: ['Số khách hàng dùng chung', (v) => `${v} khách hàng`],
  N_senders: ['Số người gửi tối thiểu', (v) => `${v} người`],
  N_max_depth: ['Độ dài chu trình tối đa', (v) => `${v} bước`],
  N_max_edges: ['Liên kết được xét tối đa', (v) => `${num(v)} liên kết`],
  B_std_dev: ['Mức lệch tối thiểu', (v) => `${v} độ lệch chuẩn`],
  K_min_signals: ['Dấu hiệu đi kèm tối thiểu', (v) => `${v} dấu hiệu`],
  W_baseline_days: ['Lịch sử tính thói quen', (v) => `${v} ngày`],
  N_min_history: ['Lịch sử tối thiểu', (v) => `${v} giao dịch`],
  N_device_new_minutes: ['Thiết bị được coi là mới', (v) => `${v} phút`],
  unusual_hours: ['Khung giờ bất thường', (v) => (Array.isArray(v) && v.length ? `${Math.min(...v)}h – ${Math.max(...v) + 1}h` : '—')],
  timezone: ['Múi giờ', (v) => String(v)],
  R_amount_multiplier: ['Số tiền cao bất thường', (v) => `gấp ${v} lần`],
  N_otp_failures: ['OTP nhập sai', (v) => `${v} lần`],
  N_untrusted_logins: ['Đăng nhập không tin cậy', (v) => `${v} lần`],
  S_otp: ['Điểm mỗi lần OTP sai', (v) => String(v)],
  S_untrusted: ['Điểm đăng nhập không tin cậy', (v) => String(v)],
  S_threshold: ['Ngưỡng điểm xác thực', (v) => String(v)],
};
function paramIcon(key) {
  if (key === 'unusual_hours') return 'moon';
  if (key === 'timezone') return 'globe';
  if (key.startsWith('W_')) return 'clock';
  if (key.startsWith('T_')) return 'banknote';
  if (key.startsWith('R_')) return 'percent';
  if (key.startsWith('B_')) return 'activity';
  if (key.startsWith('S_')) return 'shield';
  return 'hash';
}

// How each rule fires, with the configured thresholds as highlighted parts.
// `v()` marks a value; everything else is plain text.
const CONDITION = {
  'TM-01': (p, v) => ['Khớp khi tổng tiền mặt nộp hoặc rút trong ngày ở mức ', v(`${num(p.T_cash_amount * p.R_near_ratio)} – dưới ${num(p.T_cash_amount)} VND`), ' vào ', v(`từ ${p.N_days} ngày`), ' trong ', v(`${p.W_days} ngày`), '; hoặc có ', v(`từ ${p.N_count} lệnh chuyển`), ' ở mức ', v(`${num(p.T_eft_amount * p.R_near_ratio)} – dưới ${num(p.T_eft_amount)} VND`), ' trong ', v(`${p.W_hours} giờ`), '.'],
  'TM-02': (p, v) => ['Khớp khi tài khoản nhận ', v(`từ ${num(p.T_min_amount)} VND`), ' qua chuyển khoản hoặc nộp tiền rồi chuyển, rút ', v(`${pct(p.R_ratio)} – ${pct(p.R_max_ratio)}`), ' số đó trong vòng ', v(`${p.W_hours} giờ`), '.'],
  'TM-03': (p, v) => ['Khớp khi tài khoản nhận tiền từ ', v(`ít nhất ${p.N_senders} người`), ' khác nhau, tổng ', v(`từ ${num(p.T_min_amount)} VND`), ' trong ', v(`${p.W_hours} giờ`), ', rồi chuyển đi ', v(`${pct(p.R_ratio)} – ${pct(p.R_max_ratio)}`), ' số tiền đó.'],
  'TM-04': (p, v) => ['Khớp khi khoản chuyển ', v(`từ ${num(p.T_min_amount)} VND`), ' quay lại tài khoản nguồn sau ', v(`tối đa ${p.N_max_depth} bước chuyển`), ' trong ', v(`${p.W_hours} giờ`), ' và các chặng giữ ', v(`từ ${pct(p.R_value_ratio)}`), ' giá trị.'],
  'TM-05': (p, v) => ['Khớp khi số tiền lệch ', v(`từ ${p.B_std_dev} lần độ lệch chuẩn`), ' so với thói quen ', v(`${p.W_baseline_days} ngày`), ' gần nhất (cần ít nhất ', v(`${p.N_min_history} giao dịch`), ' lịch sử) và có ', v(`từ ${p.K_min_signals} dấu hiệu`), ' đi kèm: thiết bị mới, IP mới, giờ bất thường.'],
  'TM-06': (p, v) => ['Khớp khi tài khoản/khách hàng nhận tiền hoặc quốc gia truy cập nằm trong danh sách theo dõi và có ', v(`từ ${p.K_min_signals} dấu hiệu`), ' đi kèm: thiết bị mới, IP mới.'],
  'TM-07': (p, v) => ['Khớp khi tài khoản mở chưa quá ', v(`${p.N_account_age_days} ngày`), ' có ', v(`từ ${p.N_count} giao dịch`), ' với tổng ', v(`từ ${num(p.T_volume_amount)} VND`), ' trong ', v(`${p.W_hours} giờ`), '.'],
  'FRD-05': (p, v) => ['Khớp khi cùng một thiết bị đã giao dịch cho ', v(`từ ${p.N_customers} khách hàng`), ' khác nhau trong ', v(`${p.W_days} ngày`), '.'],
  'FRD-01': (p, v) => ['Khớp khi có ', v(`từ ${p.N_count} giao dịch`), ' trở lên từ cùng một tài khoản hoặc thiết bị trong ', v(`${p.W_minutes} phút`), '.'],
  'FRD-02': (p, v) => ['Khớp khi giao dịch đến từ thiết bị mới và có ', v(`từ ${p.K_min_signals} dấu hiệu`), ' đi kèm: IP mới, xác thực bất thường.'],
  'FRD-03': (p, v) => ['Khớp khi giao dịch đến từ địa chỉ IP mới và có ', v(`từ ${p.K_min_signals} dấu hiệu`), ' đi kèm: IP hoặc quốc gia trong danh sách theo dõi, thiết bị mới.'],
  'FRD-04': (p, v) => ['Khớp khi xuất hiện ', v(`từ ${p.K_min_signals} dấu hiệu`), ' chiếm đoạt tài khoản cùng lúc: thiết bị mới, IP mới, xác thực bất thường, số tiền ', v(`gấp ${p.R_amount_multiplier} lần`), ' mức trung bình.'],
  'AUTH-SIG-01': (p, v) => ['Bật khi trong ', v(`${p.W_hours} giờ`), ' có ', v(`từ ${p.N_otp_failures} lần nhập OTP sai`), ' hoặc ', v(`${p.N_untrusted_logins} lần đăng nhập không tin cậy`), ', với điểm xác thực ', v(`từ ${p.S_threshold}`), '.'],
};

const EXTRA_INFO = {
  'AUTH-SIG-01': {
    meaning: 'Tín hiệu bổ trợ tổng hợp từ nhật ký xác thực (OTP sai, đăng nhập không tin cậy). Quy tắc này không tự cộng điểm rủi ro mà cung cấp dấu hiệu "xác thực bất thường" cho FRD-02 và FRD-04.',
    check: 'Xem lịch sử đăng nhập và các lần gửi OTP của khách hàng quanh thời điểm giao dịch.',
  },
};

// "English name — Tên tiếng Việt" → Vietnamese as the title, English as the subtitle.
function splitName(name = '') {
  const [en, vi] = String(name).split(/\s+—\s+/);
  return vi ? { title: vi, subtitle: en } : { title: name, subtitle: '' };
}

function Chip({ children, color, icon, dot }) {
  const fg = color ? tile(color) : 'var(--text-secondary)';
  return (
    <span
      style={{
        display: 'inline-flex', alignItems: 'center', gap: 6, height: 28, padding: '0 12px',
        borderRadius: 999, font: '600 13px/1 var(--font-sans)', color: fg,
        background: color ? mix(fg, 13) : 'var(--surface-sunken)',
        border: `1px solid ${color ? mix(fg, 28) : 'var(--border-subtle)'}`,
      }}
    >
      {dot && <span style={{ width: 7, height: 7, borderRadius: '50%', background: dot }} />}
      {icon && <Icon name={icon} size={14} strokeWidth={2} />}
      {children}
    </span>
  );
}

function WeightRing({ weight, color }) {
  const w = Math.max(0, Math.min(1, Number(weight) || 0));
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
      <svg width="112" height="112" viewBox="0 0 112 112" aria-label={`Trọng số ${weight}`}>
        <circle cx="56" cy="56" r="46" fill="none" stroke="var(--n-150)" strokeWidth="10" />
        <circle
          cx="56" cy="56" r="46" fill="none" stroke={color} strokeWidth="10" strokeLinecap="round"
          pathLength="100" strokeDasharray={`${Math.round(w * 100)} 100`} transform="rotate(-90 56 56)"
        />
        <text x="56" y="62" textAnchor="middle" fontFamily="Be Vietnam Pro, sans-serif" fontSize="24" fontWeight="700" fill="var(--text-primary)">
          {Number(weight)}
        </text>
      </svg>
      <span style={{ font: '700 12px/1 var(--font-sans)', letterSpacing: '.08em', textTransform: 'uppercase', color: 'var(--text-muted)' }}>
        Trọng số
      </span>
    </div>
  );
}

function InfoCard({ icon, color, title, children }) {
  const fg = tile(color);
  return (
    <div
      className="lp-lift"
      style={{
        display: 'flex', flexDirection: 'column', gap: 14, padding: 24, minWidth: 0,
        background: `linear-gradient(170deg, ${mix(fg, 7, 'var(--surface-card)')} 0%, var(--surface-card) 55%)`,
        border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-panel)', boxShadow: 'var(--tile-shadow)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <span style={{ width: 42, height: 42, flex: '0 0 auto', borderRadius: 13, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: mix(fg, 15), color: fg }}>
          <Icon name={icon} size={21} strokeWidth={2} />
        </span>
        <h3 style={{ margin: 0, font: '700 14px/1.25 var(--font-sans)', letterSpacing: '.06em', textTransform: 'uppercase', color: 'var(--text-primary)' }}>
          {title}
        </h3>
      </div>
      <div style={{ font: '400 15px/1.75 var(--font-sans)', color: 'var(--text-secondary)', textWrap: 'pretty' }}>{children}</div>
    </div>
  );
}

// A highlighted threshold inside the condition sentence.
function Val({ children }) {
  return (
    <mark
      style={{
        padding: '2px 8px', margin: '0 1px', borderRadius: 8, whiteSpace: 'nowrap',
        background: mix('var(--tile-green)', 18), color: 'var(--text-primary)', fontWeight: 600,
      }}
    >
      {children}
    </mark>
  );
}

export default function RuleDetail({ route, roleCode, go, roleKey, refreshKey }) {
  const code = route.id;
  const { data, error, loading, reload } = useAsync(() => listRules(), [refreshKey]);

  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  if (loading && !data) return <Skeleton variant="card" rows={5} />;
  if (error) return <ErrorState title="Không tải được quy tắc" description={error.message} onRetry={reload} />;

  const rule = (data || []).find((r) => r.rule_code === code);
  if (!rule) {
    return (
      <InlineAlert tone="warning" icon="triangle-alert" title="Không tìm thấy quy tắc">
        Không có quy tắc “{code}”. <a href={`#/app/${roleKey}/rules`}>Về danh sách</a>.
      </InlineAlert>
    );
  }

  const group = GROUP[rule.rule_group] || { label: rule.rule_group, color: 'slate', icon: 'sliders-horizontal' };
  const accent = tile(group.color);
  const { title, subtitle } = splitName(rule.rule_name);
  const info = RULE_INFO[rule.rule_code] || EXTRA_INFO[rule.rule_code] || {};
  const params = rule.parameters || {};
  const condParts = CONDITION[rule.rule_code]?.(params, (x) => ({ v: x }));
  const paramList = Object.entries(params).map(([key, value]) => {
    const [label, fmt] = PARAM_INFO[key] || [key, (x) => (typeof x === 'object' ? JSON.stringify(x) : String(x))];
    return { key, label, value: fmt(value), icon: paramIcon(key) };
  });

  const canEdit = roleCode === 'ADMIN';
  const form = draft || {
    weight: String(rule.weight),
    is_active: rule.is_active,
    parameters: JSON.stringify(rule.parameters, null, 2),
    reason: '',
  };
  const setField = (k, v) => setDraft({ ...form, [k]: v });

  const save = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    let parsed;
    try {
      parsed = JSON.parse(form.parameters);
    } catch {
      setErr('Tham số JSON không hợp lệ.');
      return;
    }
    if (form.reason.trim().length < 5) {
      setErr('Cần nhập lý do thay đổi (≥ 5 ký tự).');
      return;
    }
    setBusy(true);
    try {
      const updated = await updateRule(code, {
        expected_version: rule.version,
        parameters: parsed,
        weight: Number(form.weight),
        is_active: form.is_active,
        reason: form.reason.trim(),
      });
      setMsg(`Đã lưu phiên bản v${updated.version}.`);
      setDraft(null);
      await reload();
    } catch (e2) {
      setErr(e2.message || 'Không lưu được quy tắc');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 1180 }}>
      {/* ── Identity header ─────────────────────────────────────────────── */}
      <section
        style={{
          display: 'flex', alignItems: 'center', gap: 28, flexWrap: 'wrap', padding: '28px 32px',
          background: `radial-gradient(70% 140% at 100% 0%, ${mix(accent, 14)} 0%, transparent 60%), var(--surface-card)`,
          border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-panel)', boxShadow: 'var(--tile-shadow)',
        }}
      >
        <span style={{ width: 64, height: 64, flex: '0 0 auto', borderRadius: 20, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: mix(accent, 15), color: accent }}>
          <Icon name={group.icon} size={30} strokeWidth={2} />
        </span>
        <div style={{ flex: '1 1 360px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <Chip color={group.color}>{rule.rule_code}</Chip>
            <Chip color={group.color} icon={group.icon}>{group.label}</Chip>
            <Chip dot={rule.is_active ? 'var(--ok-solid)' : 'var(--n-400)'}>{rule.is_active ? 'Đang bật' : 'Đang tắt'}</Chip>
            <Chip>Phiên bản v{rule.version}</Chip>
          </div>
          <h2 style={{ margin: 0, font: '700 clamp(24px, 2.4vw, 30px)/1.25 var(--font-sans)', letterSpacing: '-.01em', color: 'var(--text-primary)' }}>
            {title}
          </h2>
          {subtitle && <span style={{ font: '500 15px/1.4 var(--font-sans)', color: 'var(--text-muted)' }}>{subtitle}</span>}
        </div>
        <WeightRing weight={rule.weight} color={accent} />
      </section>

      {/* ── What · When · Check ─────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(280px,1fr))', gap: 16 }}>
        {info.meaning && (
          <InfoCard icon="book-open" color="blue" title="Nội dung quy tắc">{info.meaning}</InfoCard>
        )}
        {condParts && (
          <InfoCard icon="target" color="green" title="Điều kiện khớp">
            {condParts.map((part, i) => (typeof part === 'string' ? <React.Fragment key={i}>{part}</React.Fragment> : <Val key={i}>{part.v}</Val>))}
          </InfoCard>
        )}
        {info.check && (
          <InfoCard icon="clipboard-check" color="orange" title="Gợi ý kiểm tra">{info.check}</InfoCard>
        )}
      </div>

      {/* ── Parameters ─────────────────────────────────────────────────── */}
      {paramList.length > 0 && (
        <Panel title="Tham số hiện tại" meta={`${paramList.length} tham số`}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(210px,1fr))', gap: 12 }}>
            {paramList.map((p) => (
              <div
                key={p.key}
                style={{
                  display: 'flex', alignItems: 'center', gap: 14, padding: '14px 16px', minWidth: 0,
                  background: 'var(--n-25)', border: '1px solid var(--border-subtle)', borderRadius: 18,
                }}
              >
                <span style={{ width: 38, height: 38, flex: '0 0 auto', borderRadius: 12, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', background: mix(accent, 12), color: accent }}>
                  <Icon name={p.icon} size={18} strokeWidth={2} />
                </span>
                <span style={{ display: 'flex', flexDirection: 'column', gap: 5, minWidth: 0 }}>
                  <span style={{ font: '500 13px/1.3 var(--font-sans)', color: 'var(--text-muted)' }}>{p.label}</span>
                  <span style={{ font: '700 18px/1.2 var(--font-sans)', color: 'var(--text-primary)', fontVariantNumeric: 'tabular-nums' }}>{p.value}</span>
                </span>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {/* ── Admin editor ───────────────────────────────────────────────── */}
      <Panel title="Cấu hình">
        {msg && <InlineAlert tone="success" icon="check" title={msg} />}
        {err && <InlineAlert tone="danger" icon="triangle-alert" title={err} />}
        {!canEdit && (
          <InlineAlert tone="info" icon="eye" title="Chỉ đọc">
            Chỉ tài khoản Administrator được thay đổi cấu hình quy tắc.
          </InlineAlert>
        )}
        <form onSubmit={save} style={{ display: 'flex', flexDirection: 'column', gap: 18, marginTop: msg || err || !canEdit ? 14 : 0 }}>
          <div style={{ display: 'flex', gap: 24, alignItems: 'flex-end', flexWrap: 'wrap' }}>
            <Input
              label="Trọng số (0–1)"
              type="number"
              step="0.001"
              min="0"
              max="1"
              value={form.weight}
              onChange={(e) => setField('weight', e.target.value)}
              disabled={!canEdit || busy || rule.rule_code === 'AUTH-SIG-01'}
              style={{ width: 110 }}
            />
            <div style={{ paddingBottom: 6 }}>
              <Switch
                label="Bật quy tắc"
                checked={form.is_active}
                onChange={(val) => setField('is_active', val)}
                disabled={!canEdit || busy}
              />
            </div>
          </div>

          <details className="rule-json" style={{ border: '1px solid var(--border-subtle)', borderRadius: 18, background: 'var(--n-25)', padding: '12px 16px' }}>
            <summary style={{ cursor: 'pointer', font: '600 14px/1.4 var(--font-sans)', color: 'var(--text-primary)' }}>
              Tham số nâng cao (JSON)
            </summary>
            <div style={{ marginTop: 12 }}>
              <Textarea
                rows={10}
                value={form.parameters}
                onChange={(e) => setField('parameters', e.target.value)}
                disabled={!canEdit || busy}
                style={{ fontFamily: 'var(--font-mono)' }}
              />
            </div>
          </details>

          <Input
            label="Lý do thay đổi (≥ 5 ký tự)"
            value={form.reason}
            onChange={(e) => setField('reason', e.target.value)}
            disabled={!canEdit || busy}
          />
          <div style={{ display: 'flex', gap: 10 }}>
            <Button type="submit" variant="primary" icon="check" disabled={!canEdit || busy}>
              {busy ? 'Đang lưu…' : 'Lưu phiên bản mới'}
            </Button>
            <Button type="button" variant="secondary" onClick={() => go(`/app/${roleKey}/rules`)}>
              Về danh sách
            </Button>
          </div>
        </form>
      </Panel>
    </div>
  );
}

