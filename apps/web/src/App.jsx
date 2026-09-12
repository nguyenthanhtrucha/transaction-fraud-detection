import React, { Suspense, lazy } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './auth/AuthContext.jsx';
import ProtectedRoute from './auth/ProtectedRoute.jsx';
import { ROLES } from './config/app.js';
import LandingPage from './pages/LandingPage.jsx';
import LoginPage from './pages/LoginPage.jsx';

const AppShell = lazy(() => import('./layout/AppShell.jsx'));

function LoadingScreen() {
  return <div role="status" aria-live="polite" style={{ padding: 24 }}>Đang tải giao diện…</div>;
}

function homePath(role) {
  const r = ROLES[role] || ROLES.ANALYST;
  return `/app/${r.key}/${r.home}`;
}

// `/` — always the landing page, even for a signed-in session. Users enter the
// console through the "Đăng nhập" / "Bắt đầu giám sát" buttons; when a valid
// session already exists, `/login` skips straight to the shell (see below).
function Root() {
  return <LandingPage />;
}

// `/app/:roleKey` (or a mismatched roleKey) → the caller's real home screen.
function RoleHome() {
  const { role, loading } = useAuth();
  if (loading) return null;
  return <Navigate to={homePath(role)} replace />;
}

export default function App() {
  const { authed } = useAuth();

  return (
    <Routes>
      <Route path="/" element={<Root />} />
      <Route path="/login" element={authed ? <RoleHome /> : <LoginPage />} />

      <Route
        path="/app/:roleKey"
        element={
          <ProtectedRoute>
            <RoleHome />
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/:roleKey/:screen"
        element={
          <ProtectedRoute>
            <Suspense fallback={<LoadingScreen />}><AppShell /></Suspense>
          </ProtectedRoute>
        }
      />
      <Route
        path="/app/:roleKey/:screen/:id"
        element={
          <ProtectedRoute>
            <Suspense fallback={<LoadingScreen />}><AppShell /></Suspense>
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

