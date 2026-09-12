import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from './AuthContext.jsx';
import { Button, InlineAlert } from '../components/index.js';

// Gate for the authenticated app shell. While /auth/me is in flight we show a
// lightweight placeholder rather than bouncing to /login and back. If the API is
// unreachable the stored session is kept and retried — only a real 401 logs out.
export default function ProtectedRoute({ children }) {
  const { authed, loading, offline, error, refreshMe } = useAuth();

  if (loading) {
    return (
      <div style={{ padding: 40, maxWidth: 420, margin: '10vh auto' }}>
        <InlineAlert tone="info" icon="loader" title="Đang tải phiên đăng nhập…">
          Đang xác thực với máy chủ hệ thống giám sát giao dịch và phát hiện gian lận.
        </InlineAlert>
      </div>
    );
  }

  if (!authed && offline) {
    return (
      <div style={{ padding: 40, maxWidth: 480, margin: '10vh auto' }}>
        <InlineAlert
          tone="warning"
          title="Mất kết nối với máy chủ hệ thống giám sát giao dịch và phát hiện gian lận"
          actions={<Button onClick={() => refreshMe()}>Thử lại ngay</Button>}
        >
          {error} Phiên đăng nhập vẫn được giữ; hệ thống tự thử lại mỗi 5 giây.
        </InlineAlert>
      </div>
    );
  }

  if (!authed) return <Navigate to="/login" replace />;

  return children;
}

