import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Panel, DefinitionList, Input, Button, InlineAlert, RoleBadge } from '../components/index.js';
import { Dialog } from '../components/feedback/Dialog';
import { useAuth } from '../auth/AuthContext.jsx';
import { changePassword, updateAvatar, updateMe } from '../api/endpoints.js';
import { setLogoutReason } from '../api/http.js';
import { fmtDateTime } from '../logic/format.js';
import UserAvatar from '../layout/UserAvatar.jsx';

// Thông tin tài khoản: xem hồ sơ, đổi ảnh đại diện, cập nhật họ tên / email, đổi
// mật khẩu và đăng xuất (có hộp thoại xác nhận).

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MAX_IMAGE_MB = 10;

// Crop the picture to a centred square and shrink it to 256px JPEG, so the stored
// avatar stays small whatever the camera resolution was.
async function toAvatarDataUrl(file, size = 256) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error('Không đọc được tệp ảnh.'));
      i.src = url;
    });
    const side = Math.min(img.naturalWidth, img.naturalHeight);
    const canvas = document.createElement('canvas');
    canvas.width = size;
    canvas.height = size;
    canvas.getContext('2d').drawImage(
      img,
      (img.naturalWidth - side) / 2,
      (img.naturalHeight - side) / 2,
      side,
      side,
      0,
      0,
      size,
      size,
    );
    return canvas.toDataURL('image/jpeg', 0.85);
  } finally {
    URL.revokeObjectURL(url);
  }
}

export default function ProfilePage({ toast }) {
  const navigate = useNavigate();
  const { user, role, roleLabel, logout, updateUser } = useAuth();

  const [form, setForm] = useState({ full_name: '', email: '' });
  const [saving, setSaving] = useState(false);
  const [profileError, setProfileError] = useState('');

  const [pw, setPw] = useState({ current: '', next: '', confirm: '' });
  const [pwSaving, setPwSaving] = useState(false);
  const [pwError, setPwError] = useState('');

  const avatarInput = useRef(null);
  const [avatarBusy, setAvatarBusy] = useState(false);
  const [avatarError, setAvatarError] = useState('');

  const [confirmLogout, setConfirmLogout] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    setForm({ full_name: user?.full_name || '', email: user?.email || '' });
  }, [user?.full_name, user?.email]);

  if (!user) return null;

  const dirty = form.full_name.trim() !== (user.full_name || '') || form.email.trim() !== (user.email || '');
  const emailValid = EMAIL_RE.test(form.email.trim());

  const saveAvatar = async (dataUrl) => {
    setAvatarBusy(true);
    setAvatarError('');
    try {
      const me = await updateAvatar(dataUrl);
      updateUser(me);
      toast?.({ tone: 'success', title: dataUrl ? 'Đã cập nhật ảnh đại diện' : 'Đã xoá ảnh đại diện' });
    } catch (err) {
      setAvatarError(err.message || 'Không lưu được ảnh đại diện.');
    } finally {
      setAvatarBusy(false);
    }
  };

  const onPickAvatar = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    if (!file.type.startsWith('image/')) return setAvatarError('Vui lòng chọn một tệp ảnh.');
    if (file.size > MAX_IMAGE_MB * 1024 * 1024) return setAvatarError(`Ảnh tối đa ${MAX_IMAGE_MB} MB.`);
    try {
      await saveAvatar(await toAvatarDataUrl(file));
    } catch (err) {
      setAvatarError(err.message || 'Không xử lý được ảnh.');
    }
  };

  const onSaveProfile = async (e) => {
    e.preventDefault();
    setProfileError('');
    if (!form.full_name.trim()) return setProfileError('Họ tên không được để trống.');
    if (!emailValid) return setProfileError('Email không hợp lệ.');
    setSaving(true);
    try {
      const me = await updateMe({ full_name: form.full_name.trim(), email: form.email.trim() });
      updateUser(me);
      toast?.({ tone: 'success', title: 'Đã cập nhật thông tin' });
    } catch (err) {
      setProfileError(err.message || 'Không lưu được thông tin.');
    } finally {
      setSaving(false);
    }
  };

  const onChangePassword = async (e) => {
    e.preventDefault();
    setPwError('');
    if (pw.next.length < 12) return setPwError('Mật khẩu mới cần tối thiểu 12 ký tự.');
    if (pw.next !== pw.confirm) return setPwError('Xác nhận mật khẩu không khớp.');
    setPwSaving(true);
    try {
      await changePassword(pw.current, pw.next);
      toast?.({ tone: 'success', title: 'Đã đổi mật khẩu', body: 'Vui lòng đăng nhập lại bằng mật khẩu mới.' });
      setLogoutReason('password-changed');
      await logout();
      navigate('/login', { replace: true });
    } catch (err) {
      setPwError(err.message || 'Không đổi được mật khẩu.');
      setPwSaving(false);
    }
  };

  const onLogout = async () => {
    setLoggingOut(true);
    await logout();
    navigate('/login', { replace: true });
  };

  const displayName = user.full_name || user.username;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Thẻ nhận diện */}
      <section
        style={{
          display: 'flex', alignItems: 'center', gap: 22, flexWrap: 'wrap',
          padding: '28px 32px', background: 'var(--surface-card)',
          border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-panel)',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10 }}>
          <UserAvatar user={user} size={88} />
          <input ref={avatarInput} type="file" accept="image/*" onChange={onPickAvatar} style={{ display: 'none' }} />
          <div style={{ display: 'flex', gap: 6 }}>
            <Button size="sm" variant="secondary" disabled={avatarBusy} onClick={() => avatarInput.current?.click()}>
              {avatarBusy ? 'Đang lưu…' : 'Đổi ảnh'}
            </Button>
            {user.avatar_url && (
              <Button size="sm" variant="ghost" disabled={avatarBusy} onClick={() => saveAvatar(null)}>
                Xoá ảnh
              </Button>
            )}
          </div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6, minWidth: 0, flex: 1 }}>
          <span style={{ font: '700 28px/1.2 var(--font-sans)', color: 'var(--text-primary)' }}>{user.username}</span>
          <span style={{ font: '400 17px/1.3 var(--font-sans)', color: 'var(--text-secondary)' }}>{displayName}</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <RoleBadge role={role} size="sm" />
            {user.last_login && (
              <span style={{ font: '400 13px/1 var(--font-sans)', color: 'var(--text-muted)' }}>
                Đăng nhập gần nhất {fmtDateTime(user.last_login)}
              </span>
            )}
          </span>
          {avatarError && <InlineAlert tone="danger" icon="triangle-alert">{avatarError}</InlineAlert>}
        </div>
        <Button variant="danger-quiet" icon="log-out" onClick={() => setConfirmLogout(true)}>
          Đăng xuất
        </Button>
      </section>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 18, alignItems: 'flex-start' }}>
        <div style={{ flex: '1 1 340px', minWidth: 0 }}>
          <Panel title="Thông tin tài khoản">
            <DefinitionList
              columns={1}
              items={[
                { label: 'Tên đăng nhập', value: user.username, mono: true },
                { label: 'Họ tên', value: user.full_name || '—' },
                { label: 'Email', value: user.email || '—' },
                { label: 'Vai trò', value: roleLabel || user.role },
                { label: 'Đăng nhập gần nhất', value: user.last_login ? fmtDateTime(user.last_login) : '—', mono: true },
              ]}
            />
          </Panel>
        </div>

        <div style={{ flex: '2 1 460px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 18 }}>
          <Panel title="Cập nhật thông tin">
            <form onSubmit={onSaveProfile} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <Input
                label="Họ tên"
                value={form.full_name}
                maxLength={255}
                onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
              />
              <Input
                label="Email"
                type="email"
                value={form.email}
                maxLength={255}
                error={form.email && !emailValid ? 'Email không hợp lệ' : undefined}
                onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
              />
              {profileError && <InlineAlert tone="danger" icon="triangle-alert">{profileError}</InlineAlert>}
              <div style={{ display: 'flex', gap: 10 }}>
                <Button type="submit" variant="primary" icon="save" disabled={!dirty || saving}>
                  {saving ? 'Đang lưu…' : 'Lưu thay đổi'}
                </Button>
                {dirty && (
                  <Button
                    variant="ghost"
                    onClick={() => setForm({ full_name: user.full_name || '', email: user.email || '' })}
                  >
                    Hoàn tác
                  </Button>
                )}
              </div>
            </form>
          </Panel>

          <Panel title="Đổi mật khẩu">
            <form onSubmit={onChangePassword} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <Input
                id="password-username"
                name="username"
                label="Tên đăng nhập"
                autoComplete="username"
                value={user.username}
                readOnly
              />
              <Input
                id="current-password"
                name="currentPassword"
                label="Mật khẩu hiện tại"
                type="password"
                autoComplete="current-password"
                value={pw.current}
                onChange={(e) => setPw((p) => ({ ...p, current: e.target.value }))}
              />
              <Input
                id="new-password"
                name="newPassword"
                label="Mật khẩu mới"
                type="password"
                autoComplete="new-password"
                value={pw.next}
                onChange={(e) => setPw((p) => ({ ...p, next: e.target.value }))}
              />
              <Input
                id="confirm-password"
                name="confirmPassword"
                label="Xác nhận mật khẩu mới"
                type="password"
                autoComplete="new-password"
                value={pw.confirm}
                error={pw.confirm && pw.confirm !== pw.next ? 'Không khớp với mật khẩu mới' : undefined}
                onChange={(e) => setPw((p) => ({ ...p, confirm: e.target.value }))}
              />
              {pwError && <InlineAlert tone="danger" icon="triangle-alert">{pwError}</InlineAlert>}
              <div>
                <Button
                  type="submit"
                  variant="secondary"
                  icon="key-round"
                  disabled={pwSaving || !pw.current || !pw.next || !pw.confirm}
                >
                  {pwSaving ? 'Đang đổi…' : 'Đổi mật khẩu'}
                </Button>
              </div>
            </form>
          </Panel>
        </div>
      </div>

      <Dialog
        open={confirmLogout}
        tone="danger"
        icon="log-out"
        title="Đăng xuất khỏi hệ thống giám sát giao dịch và phát hiện gian lận?"
        description="Bạn có chắc chắn muốn đăng xuất không? Các thay đổi chưa lưu trên trang hiện tại sẽ bị mất."
        onClose={() => !loggingOut && setConfirmLogout(false)}
        footer={
          <>
            <Button variant="ghost" disabled={loggingOut} onClick={() => setConfirmLogout(false)}>
              Huỷ
            </Button>
            <Button variant="danger" icon="log-out" disabled={loggingOut} onClick={onLogout}>
              {loggingOut ? 'Đang đăng xuất…' : 'Đăng xuất'}
            </Button>
          </>
        }
      />
    </div>
  );
}
