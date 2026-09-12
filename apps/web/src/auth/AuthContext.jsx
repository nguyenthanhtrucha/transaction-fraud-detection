import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import {
  clearTokens,
  getRefreshToken,
  isAuthenticated,
  lastActivity,
  markActivity,
  onAuthLost,
  onRemoteActivity,
  onSessionShared,
  sessionReady,
  setLogoutReason,
} from '../api/http.js';
import { getMe, login as apiLogin, logout as apiLogout } from '../api/endpoints.js';
import { ROLES, roleFromAny } from '../config/app.js';

const AuthContext = createContext(null);

// While the API is unreachable, re-check the stored session this often.
const RETRY_MS = 5000;
// No keyboard / mouse / touch activity for this long (across all open tabs) ends
// the session, like a banking console. The server also caps a session at 8 hours.
export const IDLE_MINUTES = 15;
const IDLE_MS = IDLE_MINUTES * 60 * 1000;
const ACTIVITY_EVENTS = ['mousemove', 'mousedown', 'keydown', 'wheel', 'touchstart', 'scroll'];

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // Until the tab knows whether a session exists (own storage or another tab).
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  // A stored session exists but the server could not be reached (network error / 5xx).
  // The tokens are kept and retried instead of bouncing the user to /login.
  const [offline, setOffline] = useState(false);

  const loadMe = useCallback(async ({ silent = false } = {}) => {
    if (!isAuthenticated()) {
      setUser(null);
      setOffline(false);
      setLoading(false);
      return null;
    }
    // A session left idle past the limit (e.g. tab kept in the background) is over.
    const last = lastActivity();
    if (last && Date.now() - last > IDLE_MS) {
      setLogoutReason('idle');
      clearTokens();
      setUser(null);
      setOffline(false);
      setLoading(false);
      return null;
    }
    if (!silent) setLoading(true);
    try {
      const me = await getMe();
      setUser(me);
      setError('');
      setOffline(false);
      return me;
    } catch (e) {
      const sessionGone = e.status === 401 || !isAuthenticated();
      if (sessionGone) setUser(null);
      setOffline(!sessionGone);
      setError(e.message || 'Không xác thực được phiên đăng nhập');
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    sessionReady.then(() => {
      if (!cancelled) loadMe();
    });
    const offLost = onAuthLost(() => {
      setUser(null);
      setOffline(false);
      setLoading(false);
    });
    // Another tab signed in while this one was open on the login page.
    const offShared = onSessionShared(() => loadMe({ silent: true }));
    return () => {
      cancelled = true;
      offLost();
      offShared();
    };
  }, [loadMe]);

  useEffect(() => {
    if (!offline || user) return undefined;
    const timer = setInterval(() => loadMe({ silent: true }), RETRY_MS);
    return () => clearInterval(timer);
  }, [offline, user, loadMe]);

  const login = useCallback(async (username, password) => {
    setError('');
    await apiLogin(username, password);
    // Let getMe's own error (e.g. API unreachable) reach the login form verbatim.
    const me = await getMe();
    setUser(me);
    setOffline(false);
    return me;
  }, []);

  const logout = useCallback(async () => {
    const refresh = getRefreshToken();
    try {
      if (refresh) await apiLogout(refresh);
    } catch {
      // Local logout must still succeed when the API is unavailable.
    }
    clearTokens();
    setUser(null);
    setOffline(false);
  }, []);

  // Idle timeout: any activity in any open tab restarts the countdown.
  const logoutRef = useRef(logout);
  logoutRef.current = logout;
  useEffect(() => {
    if (!user) return undefined;
    let timer;
    const arm = () => {
      clearTimeout(timer);
      const last = lastActivity() || Date.now();
      timer = setTimeout(() => {
        setLogoutReason('idle');
        logoutRef.current();
      }, Math.max(0, last + IDLE_MS - Date.now()));
    };
    let lastLocal = 0;
    const onActivity = () => {
      const now = Date.now();
      if (now - lastLocal < 5_000) return;
      lastLocal = now;
      markActivity();
      arm();
    };
    ACTIVITY_EVENTS.forEach((ev) => window.addEventListener(ev, onActivity, { passive: true }));
    const offRemote = onRemoteActivity(arm);
    markActivity(true);
    arm();
    return () => {
      clearTimeout(timer);
      ACTIVITY_EVENTS.forEach((ev) => window.removeEventListener(ev, onActivity));
      offRemote();
    };
  }, [user]);

  const value = useMemo(() => {
    const role = roleFromAny(user?.role) || null;
    return {
      user,
      role,
      roleKey: user?.role_key || (role ? ROLES[role]?.key : null),
      roleLabel: user?.role_label || (role ? ROLES[role]?.label : null),
      home: user?.home || (role ? ROLES[role]?.home : 'dashboard'),
      authed: Boolean(user),
      loading,
      offline,
      error,
      login,
      logout,
      refreshMe: loadMe,
      // Replace the identity in place (after a profile edit) without the loading
      // flash a full refreshMe() would cause.
      updateUser: setUser,
    };
  }, [user, loading, offline, error, login, logout, loadMe]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth phải được dùng bên trong <AuthProvider>');
  return ctx;
}

