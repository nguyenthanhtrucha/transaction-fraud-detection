import React, { useEffect, useState } from 'react';
import {
  Panel, DefinitionList, Select, Switch, Input, Button, InlineAlert, Skeleton, ErrorState, StatusBadge, Badge,
} from '../components/index.js';
import { useAsync } from '../hooks/useAsync.js';
import {
  listUsers, updateUser, unlockUserLogin, listWatchlist, updateWatchlist, deactivateWatchlist,
} from '../api/endpoints.js';
import { fmtDateTime } from '../logic/format.js';
import { WATCHLIST_SOURCE_LABEL } from '../api/adapters.js';

const ROLE_OPTIONS = [
  { value: 'ANALYST', label: 'Analyst' },
  { value: 'COMPLIANCE_OFFICER', label: 'Compliance Officer' },
  { value: 'ADMIN', label: 'Administrator' },
];

export default function AdminRecordDetail({ route, roleCode, go, roleKey, currentUser, refreshKey, onRecordCode }) {
  const kind = route.screen; // 'users' | 'watchlist'
  const id = route.id;
  const canEdit = roleCode === 'ADMIN';

  const { data, error, loading, reload } = useAsync(
    () => (kind === 'users' ? listUsers({ limit: 200 }) : listWatchlist({ limit: 500 })),
    [kind, refreshKey],
  );

  useEffect(() => {
    const found = (data || []).find((x) => (kind === 'users' ? x.user_id : x.watchlist_id) === id);
    if (found) onRecordCode?.(kind === 'users' ? found.username : found.watchlist_code);
  }, [data, id]); // eslint-disable-line react-hooks/exhaustive-deps

  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [msg, setMsg] = useState('');

  if (loading && !data) return <Skeleton variant="card" rows={4} />;
  if (error) return <ErrorState title="Không tải được bản ghi" description={error.message} onRetry={reload} />;

  const idField = kind === 'users' ? 'user_id' : 'watchlist_id';
  const record = (data || []).find((x) => x[idField] === id);
  if (!record) {
    return (
      <InlineAlert tone="warning" icon="triangle-alert" title="Không tìm thấy bản ghi">
        <a href={`#/app/${roleKey}/${kind}`}>Về danh sách</a>.
      </InlineAlert>
    );
  }

  const f = form || (kind === 'users'
    ? { role: record.role, is_active: record.is_active, reason: '' }
    : { is_active: record.is_active, reason: '', expires_at: record.expires_at ? record.expires_at.slice(0, 16) : '' });
  const set = (k, v) => setForm({ ...f, [k]: v });

  const submit = async (e) => {
    e.preventDefault();
    setErr('');
    setMsg('');
    if (f.reason.trim().length < 5) {
      setErr('Cần nhập lý do (≥ 5 ký tự).');
      return;
    }
    setBusy(true);
    try {
      if (kind === 'users') {
        await updateUser(id, { role: f.role, is_active: f.is_active, reason: f.reason.trim() });
      } else {
        await updateWatchlist(id, {
          is_active: f.is_active,
          reason: f.reason.trim(),
          expires_at: f.expires_at ? new Date(f.expires_at).toISOString() : null,
        });
      }
      setMsg('Đã lưu thay đổi.');
      setForm(null);
      await reload();
    } catch (e2) {
      setErr(e2.message || 'Không lưu được');
    } finally {
      setBusy(false);
    }
  };

  const deactivate = async () => {
    const reason = f.reason.trim();
    if (reason.length < 5) {
      setErr('Cần nhập lý do (≥ 5 ký tự) trước khi ngừng theo dõi.');
      return;
    }
    setBusy(true);
    setErr('');
    try {
      await deactivateWatchlist(id, reason);
      setMsg('Đã ngừng theo dõi.');
      setForm(null);
      await reload();
    } catch (e2) {
      setErr(e2.message || 'Không thực hiện được');
    } finally {
      setBusy(false);
    }
  };

  // Temporary lock after too many wrong passwords (kept server-side in login_attempts).
  const lockedUntil = kind === 'users' ? record.login_locked_until : null;

  const unlock = async () => {
    const reason = f.reason.trim();
    if (reason.length < 5) {
      setErr('Cần nhập lý do (≥ 5 ký tự) trước khi mở khoá.');
      return;
    }
    setBusy(true);
    setErr('');
    setMsg('');
    try {
      await unlockUserLogin(id, reason);
      setMsg('Đã mở khoá đăng nhập.');
      setForm(null);
      await reload();
    } catch (e2) {
      setErr(e2.message || 'Không thực hiện được');
    } finally {
      setBusy(false);
    }
  };

  const defs = kind === 'users'
    ? [
        { label: 'Họ tên', value: record.full_name },
        { label: 'Nhóm', value: record.team || '—' },
        { label: 'Tên đăng nhập', value: record.username, mono: true },
        { label: 'Email', value: record.email, mono: true },
        { label: 'Vai trò', value: record.role },
        { label: 'Trạng thái', value: <StatusBadge status={record.is_active ? 'ACTIVE' : 'DISABLED'} size="sm" /> },
        {
          label: 'Đăng nhập',
          value: lockedUntil
            ? <Badge tone="danger" size="sm">Tạm khoá đến {fmtDateTime(lockedUntil)}</Badge>
            : 'Bình thường',
        },
      ]
    : [
        { label: 'Mã', value: record.watchlist_code, mono: true },
        { label: 'Loại', value: record.entity_type, mono: true },
        { label: 'Giá trị', value: record.entity_value, mono: true },
        { label: 'Nguồn', value: WATCHLIST_SOURCE_LABEL[record.source] || record.source },
        { label: 'Lý do', value: record.reason },
        { label: 'Hiệu lực từ', value: fmtDateTime(record.effective_from), mono: true },
        { label: 'Hết hạn', value: record.expires_at ? fmtDateTime(record.expires_at) : 'Không', mono: true },
        { label: 'Trạng thái', value: <StatusBadge status={record.is_active ? 'ACTIVE' : 'DISABLED'} size="sm" /> },
      ];

  const selfUser = kind === 'users' && currentUser && currentUser.user_id === id;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 720 }}>
      <Panel
        title={kind === 'users' ? 'Người dùng' : 'Mục theo dõi'}
        actions={<Badge tone="neutral" mono size="sm">{kind === 'users' ? record.username : record.watchlist_code}</Badge>}
      >
        <DefinitionList items={defs} columns={2} />
      </Panel>

      <Panel title="Thay đổi">
        {msg && <InlineAlert tone="success" icon="check" title={msg} />}
        {err && <InlineAlert tone="danger" icon="triangle-alert" title={err} />}
        {!canEdit ? (
          <InlineAlert tone="info" icon="eye" title="Chỉ đọc">
            Chỉ tài khoản Administrator được thay đổi bản ghi này.
          </InlineAlert>
        ) : (
          <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: 14, marginTop: 8 }}>
            {kind === 'users' && (
              <Select
                label="Vai trò"
                options={ROLE_OPTIONS}
                value={f.role}
                onChange={(e) => set('role', e.target.value)}
                disabled={busy || selfUser}
              />
            )}
            {kind === 'watchlist' && (
              <Input
                label="Hết hạn (tuỳ chọn)"
                type="datetime-local"
                value={f.expires_at}
                onChange={(e) => set('expires_at', e.target.value)}
                disabled={busy}
              />
            )}
            <Switch
              label={kind === 'users' ? 'Tài khoản đang hoạt động' : 'Đang theo dõi'}
              checked={f.is_active}
              onChange={(val) => set('is_active', val)}
              disabled={busy || selfUser}
            />
            <Input
              label="Lý do (≥ 5 ký tự)"
              value={f.reason}
              onChange={(e) => set('reason', e.target.value)}
              disabled={busy}
            />
            {selfUser && (
              <InlineAlert tone="warning" icon="triangle-alert">
                Không thể tự hạ quyền hoặc vô hiệu hoá tài khoản Administrator đang đăng nhập.
              </InlineAlert>
            )}
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <Button type="submit" variant="primary" icon="check" disabled={busy}>
                {busy ? 'Đang lưu…' : 'Lưu thay đổi'}
              </Button>
              {lockedUntil && (
                <Button type="button" variant="secondary" disabled={busy} onClick={unlock}>
                  Mở khoá đăng nhập
                </Button>
              )}
              {kind === 'watchlist' && record.is_active && (
                <Button type="button" variant="secondary" icon="circle-slash" disabled={busy} onClick={deactivate}>
                  Ngừng theo dõi
                </Button>
              )}
              <Button type="button" variant="ghost" onClick={() => go(`/app/${roleKey}/${kind}`)}>
                Về danh sách
              </Button>
            </div>
          </form>
        )}
      </Panel>
    </div>
  );
}

