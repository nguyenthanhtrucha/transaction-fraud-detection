import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Input, Button, Icon } from '../components/index.js';
import { useAuth, IDLE_MINUTES } from '../auth/AuthContext.jsx';
import { takeLogoutReason } from '../api/http.js';
import { ROLES } from '../config/app.js';

// The login screen sits on a dark photo and uses the console's dark palette
// (data-theme="dark"): lime accent on the heading, the card title and the primary
// button — the same greens as the app itself. The sign-in card is frosted grey
// glass; its inputs stay white, so the card re-declares the input tokens.
const LIME = '#B6F24A';
const LIME_GRADIENT = 'linear-gradient(90deg, #D4FA8A 0%, #B6F24A 45%, #8FD93A 100%)';

const CARD_TOKENS = {
  '--surface-card': '#FFFFFF',
  '--n-50': '#EEF1E9',
  '--text-primary': '#17212B',
  '--text-faint': '#616C72',
  '--border-default': 'rgba(255,255,255,.55)',
  '--accent': '#B6F24A',
  '--accent-hover': '#C8F76C',
  '--accent-fg': '#141516',
  '--focus-ring': 'rgba(182,242,74,.40)',
};

// Why the previous session ended — shown once above the form.
const REASON_TEXT = {
  idle: `Phiên đăng nhập đã kết thúc do không hoạt động ${IDLE_MINUTES} phút. Vui lòng đăng nhập lại.`,
  expired: 'Phiên làm việc đã hết hạn. Vui lòng đăng nhập lại.',
  'password-changed': 'Mật khẩu đã được cập nhật. Hãy nhập mật khẩu mới; nếu trình duyệt tự điền mật khẩu cũ, hãy xoá giá trị đó trước khi đăng nhập.',
};

export default function LoginPage() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState('');

  // Read (and clear) the logout reason after mount. Only ever *sets* the notice,
  // so a second effect run (StrictMode) cannot wipe it.
  useEffect(() => {
    const reason = takeLogoutReason();
    if (reason && REASON_TEXT[reason]) setNotice(REASON_TEXT[reason]);
  }, []);

  const onSignIn = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const me = await login(username.trim(), password);
      const role = ROLES[me.role] || ROLES.ANALYST;
      navigate(`/app/${me.role_key || role.key}/${me.home || role.home}`, { replace: true });
    } catch (err) {
      setError(err.message || 'Đăng nhập thất bại');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      data-theme="dark"
      className="login-page"
      style={{
        position: 'relative',
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '40px 24px',
        overflow: 'hidden',
        background: "#141516 url('images/login-bg.jpg') center/cover no-repeat",
        fontFamily: 'var(--font-sans)',
        color: 'var(--text-primary)',
      }}
    >
      <div aria-hidden="true" style={{ position: 'absolute', inset: 0, pointerEvents: 'none', background: 'rgba(9,12,11,.80)' }} />
      <div
        aria-hidden="true"
        style={{
          position: 'absolute',
          inset: 0,
          pointerEvents: 'none',
          backgroundImage:
            'linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px)',
          backgroundSize: '72px 72px',
        }}
      />
      <div style={{ position: 'relative', width: '100%', maxWidth: 780, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 40 }}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 20, textAlign: 'center' }}>
          <img src="images/logo-inverse.svg" alt="hệ thống giám sát giao dịch và phát hiện gian lận" style={{ height: 48, width: 'auto' }} />
          <h1 style={{ margin: 0, display: 'flex', flexDirection: 'column', gap: 8, font: '700 42px/1.2 var(--font-sans)', letterSpacing: '-.01em', color: '#FFFFFF' }}>
            <span>HỆ THỐNG GIÁM SÁT GIAO DỊCH</span>
            <span
              style={{
                backgroundImage: LIME_GRADIENT,
                WebkitBackgroundClip: 'text',
                backgroundClip: 'text',
                color: 'transparent',
                filter: 'drop-shadow(0 0 18px rgba(182,242,74,.25))',
              }}
            >
              VÀ PHÁT HIỆN GIAN LẬN
            </span>
          </h1>
        </div>

        <form
          onSubmit={onSignIn}
          style={{
            ...CARD_TOKENS,
            width: '100%',
            display: 'flex',
            flexDirection: 'column',
            gap: 24,
            padding: '44px 52px',
            // Frosted grey glass over the photo.
            background: 'rgba(255,255,255,.08)',
            border: '1px solid rgba(255,255,255,.18)',
            borderRadius: 'var(--radius-panel)',
            backdropFilter: 'blur(10px)',
            WebkitBackdropFilter: 'blur(10px)',
            boxShadow: '0 30px 60px -30px rgba(0,0,0,.7), inset 0 1px 0 rgba(255,255,255,.08)',
          }}
        >
          <span style={{ alignSelf: 'center', font: '700 18px/1 var(--font-sans)', letterSpacing: '.08em', textTransform: 'uppercase', color: LIME }}>
            Đăng nhập
          </span>

          {notice && (
            <p
              role="status"
              style={{
                margin: 0,
                display: 'flex',
                alignItems: 'flex-start',
                gap: 10,
                padding: '12px 16px',
                borderRadius: 14,
                background: 'rgba(182,242,74,.10)',
                border: '1px solid rgba(182,242,74,.35)',
                font: '500 15px/1.5 var(--font-sans)',
                color: '#E4EAE4',
              }}
            >
              <span style={{ color: LIME, marginTop: 2 }}><Icon name="clock" size={17} /></span>
              {notice}
            </p>
          )}

          <label style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <span style={{ font: '600 17px/1.3 var(--font-sans)', color: '#E4EAE4' }}>Tên đăng nhập</span>
            <Input
              id="login-username"
              name="username"
              size="lg"
              style={{ fontSize: 17 }}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </label>

          <label style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <span style={{ font: '600 17px/1.3 var(--font-sans)', color: '#E4EAE4' }}>Mật khẩu</span>
            <Input
              id="login-password"
              name="password"
              size="lg"
              style={{ fontSize: 17 }}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </label>

          {error && (
            <p role="alert" style={{ margin: 0, font: '500 14px/1.45 var(--font-sans)', color: '#FCA5A5' }}>
              {error}
            </p>
          )}

          <div style={{ display: 'flex', justifyContent: 'center', marginTop: 4 }}>
            <Button
              type="submit"
              variant="primary"
              size="lg"
              icon="log-in"
              disabled={loading}
              style={{ height: 46, padding: '0 28px', fontSize: 17, fontWeight: 600 }}
            >
              {loading ? 'Đang đăng nhập…' : 'Đăng nhập'}
            </Button>
          </div>
        </form>

        <a href="#/" style={{ font: '400 16px/1 var(--font-sans)', color: '#C8D3CC' }}>
          Quay lại trang giới thiệu
        </a>
      </div>
    </div>
  );
}
