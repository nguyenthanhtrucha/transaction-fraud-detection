import React, { useState } from 'react';
import { Panel, Input, Select, Textarea, Button, InlineAlert } from '../components/index.js';
import {
  openCaseFromAlert,
  createReport,
  createUser,
  createWatchlist,
  listAlerts,
  listCases,
} from '../api/endpoints.js';

// People type business codes (ALT-…, CASE-…); the API is keyed by UUID.
async function alertIdFromCode(code) {
  const found = await listAlerts({ q: code, envelope: true, limit: 1 });
  const alert = (found.items || []).find((a) => a.alert_code === code.toUpperCase());
  if (!alert) throw new Error(`Không tìm thấy cảnh báo ${code}`);
  return alert.alert_id;
}
async function caseIdFromCode(code) {
  const found = (await listCases({ limit: 200 })).find((c) => c.case_code === code.toUpperCase());
  if (!found) throw new Error(`Không tìm thấy vụ việc ${code}`);
  return found.case_id;
}

// Real create forms. Each kind maps to a backend endpoint; on success we navigate
// back to the relevant list (or the created record).

// Backend validation errors come back as raw Pydantic / HTTP English. Map the
// common ones to Vietnamese so the whole console stays localised.
function viError(msg) {
  if (!msg) return 'Không tạo được bản ghi';
  const m = String(msg);
  let hit;
  if ((hit = m.match(/at least (\d+) characters?/i))) return `Giá trị cần có ít nhất ${hit[1]} ký tự.`;
  if ((hit = m.match(/at most (\d+) characters?/i))) return `Giá trị không được vượt quá ${hit[1]} ký tự.`;
  if (/valid email address|@-sign/i.test(m)) return 'Email không hợp lệ.';
  if (/field required/i.test(m)) return 'Thiếu trường bắt buộc.';
  if (/already exists|duplicate/i.test(m)) return 'Giá trị này đã tồn tại trên hệ thống.';
  if (/valid uuid/i.test(m)) return 'Mã UUID không hợp lệ.';
  if (/not found/i.test(m)) return 'Không tìm thấy bản ghi tham chiếu.';
  return m;
}

// Field label without its "(≥ N ký tự)" hint — for building error sentences.
const bareLabel = (label) => label.replace(/\s*\(.*?\)\s*$/, '').trim();

const FORMS = {
  cases: {
    backTo: 'cases',
    title: 'Mở vụ việc từ cảnh báo',
    intro: 'Vụ việc điều tra được mở từ một cảnh báo của khách hàng.',
    fields: [{ key: 'alert_code', label: 'Mã cảnh báo', type: 'text', mono: true, required: true, placeholder: 'ALT-260911-000123' }],
    submit: async (v) => {
      const res = await openCaseFromAlert(await alertIdFromCode(v.alert_code.trim()));
      return { goTo: `cases/${res.case_id}` };
    },
  },
  reports: {
    backTo: 'reports',
    title: 'Báo cáo STR / SAR mới',
    intro: 'Lập báo cáo STR/SAR cho một vụ việc đã vào điều tra. Báo cáo đi qua các bước lưu nháp, trình duyệt và phê duyệt; mọi bước đều ghi dấu vết kiểm toán.',
    fields: [
      { key: 'case_code', label: 'Mã vụ việc', type: 'text', mono: true, required: true, placeholder: 'CASE-2026-000123' },
      { key: 'narrative', label: 'Tóm tắt (≥ 20 ký tự)', type: 'textarea', rows: 6, required: true, min: 20, placeholder: 'Tóm tắt hành vi nghi ngờ và cơ sở lập báo cáo.' },
    ],
    submit: async (v) => {
      await createReport(await caseIdFromCode(v.case_code.trim()), v.narrative.trim());
      return { goTo: 'reports' };
    },
  },
  users: {
    backTo: 'users',
    title: 'Thêm người dùng',
    intro: 'Tài khoản người dùng nội bộ và vai trò được gán. Mật khẩu tối thiểu 12 ký tự.',
    fields: [
      { key: 'full_name', label: 'Họ tên', type: 'text', required: true },
      { key: 'username', label: 'Tên đăng nhập', type: 'text', mono: true, required: true, placeholder: 'mainth' },
      { key: 'email', label: 'Email', type: 'text', required: true, placeholder: 'mainth@tmfd.local' },
      { key: 'password', label: 'Mật khẩu (≥ 12 ký tự)', type: 'password', required: true, min: 12 },
      {
        key: 'role', label: 'Vai trò', type: 'select', required: true, options: [
          { value: '', label: '— Chọn vai trò —' },
          { value: 'ANALYST', label: 'Analyst' },
          { value: 'COMPLIANCE_OFFICER', label: 'Compliance Officer' },
          { value: 'ADMIN', label: 'Administrator' },
        ],
      },
    ],
    submit: async (v) => {
      await createUser({
        username: v.username.trim(),
        email: v.email.trim(),
        full_name: v.full_name.trim(),
        password: v.password,
        role: v.role,
      });
      return { goTo: 'users' };
    },
  },
  watchlist: {
    backTo: 'watchlist',
    title: 'Thêm mục theo dõi',
    intro: 'Khách hàng, tài khoản, thiết bị, IP hoặc quốc gia đang theo dõi.',
    fields: [
      {
        key: 'entity_type', label: 'Loại', type: 'select', required: true, options: [
          { value: '', label: '— Chọn loại —' },
          { value: 'CUSTOMER', label: 'Khách hàng' },
          { value: 'ACCOUNT', label: 'Tài khoản' },
          { value: 'DEVICE', label: 'Thiết bị' },
          { value: 'IP', label: 'Địa chỉ IP' },
          { value: 'COUNTRY', label: 'Quốc gia (mã 2 ký tự)' },
        ],
      },
      { key: 'entity_value', label: 'Giá trị thực thể', type: 'text', mono: true, required: true, placeholder: 'Số tài khoản, mã khách hàng CUS-…, IP hoặc mã quốc gia' },
      {
        key: 'source', label: 'Nguồn', type: 'select', required: true, options: [
          { value: '', label: '— Chọn nguồn —' },
          { value: 'INTERNAL', label: 'Nội bộ' },
          { value: 'LAW_ENFORCEMENT', label: 'Cơ quan công an' },
          { value: 'SBV', label: 'Ngân hàng Nhà nước' },
          { value: 'FATF', label: 'FATF' },
        ],
      },
      { key: 'reason', label: 'Lý do (≥ 5 ký tự)', type: 'textarea', rows: 3, required: true, min: 5 },
    ],
    submit: async (v) => {
      await createWatchlist({
        entity_type: v.entity_type,
        entity_value: v.entity_value.trim(),
        source: v.source,
        reason: v.reason.trim(),
      });
      return { goTo: 'watchlist' };
    },
  },
};

export default function CreatePage({ cfg, roleKey, go, toast, reloadShell }) {
  const form = FORMS[cfg.createKind];
  const [values, setValues] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  if (cfg.createKind === 'rules') {
    return (
      <InlineAlert tone="info" icon="sliders-horizontal" title="Quy tắc được quản lý qua chỉnh sửa">
        Danh mục quy tắc TM/FRD được nạp sẵn từ máy chủ. Mở một quy tắc trong danh sách để chỉnh trọng số, tham số và bật/tắt — mỗi thay đổi tạo phiên bản mới và ghi dấu vết kiểm toán.
      </InlineAlert>
    );
  }

  if (!form) {
    return <InlineAlert tone="warning" icon="triangle-alert" title="Không hỗ trợ tạo mới ở màn hình này" />;
  }

  const set = (k) => (e) => setValues((v) => ({ ...v, [k]: e.target.value }));
  // Passwords keep leading/trailing spaces; everything else is trimmed.
  const lenOf = (f) => (f.type === 'password' ? String(values[f.key] || '') : String(values[f.key] || '').trim()).length;
  const missing = form.fields.filter((f) => f.required && !String(values[f.key] || '').trim());
  const tooShort = form.fields.filter((f) => f.min && lenOf(f) > 0 && lenOf(f) < f.min);
  const canSubmit = missing.length === 0 && tooShort.length === 0 && !busy;

  const onSubmit = async (e) => {
    e.preventDefault();
    if (missing.length > 0 || busy) return;
    if (tooShort.length > 0) {
      const f = tooShort[0];
      setError(`${bareLabel(f.label)} cần có ít nhất ${f.min} ký tự.`);
      return;
    }
    setBusy(true);
    setError('');
    try {
      const res = await form.submit(values);
      toast?.({ title: cfg.title, body: 'Đã tạo bản ghi trên máy chủ hệ thống giám sát giao dịch và phát hiện gian lận.' });
      reloadShell?.();
      go(`/app/${roleKey}/${res?.goTo || form.backTo}`);
    } catch (err) {
      setError(viError(err.message));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={onSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 720 }}>
      <Panel title={form.title}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-muted)', textWrap: 'pretty' }}>
            {form.intro}
          </p>
          {form.fields.map((f) =>
            f.type === 'textarea' ? (
              <Textarea key={f.key} label={f.label + (f.required ? ' *' : '')} rows={f.rows || 3}
                value={values[f.key] || ''} onChange={set(f.key)} placeholder={f.placeholder} />
            ) : f.type === 'select' ? (
              <Select key={f.key} label={f.label + (f.required ? ' *' : '')} options={f.options}
                value={values[f.key] || ''} onChange={set(f.key)} />
            ) : (
              <Input key={f.key} label={f.label + (f.required ? ' *' : '')} type={f.type === 'password' ? 'password' : 'text'}
                mono={f.mono} value={values[f.key] || ''} onChange={set(f.key)} placeholder={f.placeholder} />
            ),
          )}
          {error && <InlineAlert tone="danger" icon="triangle-alert" title="Lỗi">{error}</InlineAlert>}
        </div>
      </Panel>

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <Button type="submit" variant="primary" icon="check" disabled={!canSubmit}>
          {busy ? 'Đang tạo…' : 'Tạo'}
        </Button>
        <Button type="button" variant="secondary" onClick={() => go(`/app/${roleKey}/${form.backTo}`)}>
          Huỷ
        </Button>
        {missing.length > 0 ? (
          <span style={{ alignSelf: 'center', font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>
            Còn thiếu: {missing.map((f) => bareLabel(f.label)).join(', ')}
          </span>
        ) : tooShort.length > 0 ? (
          <span style={{ alignSelf: 'center', font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>
            {bareLabel(tooShort[0].label)} cần có ít nhất {tooShort[0].min} ký tự.
          </span>
        ) : null}
      </div>
    </form>
  );
}

