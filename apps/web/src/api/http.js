// Low-level HTTP client for the hệ thống giám sát giao dịch và phát hiện gian lận API.
// - attaches the JWT access token
// - on a 401, refreshes once and replays the original request
// - on refresh failure, clears tokens and bounces to the HashRouter login route
// - network failures (API down) never clear the session — they surface as ApiError(0)
//
// Session storage: tokens live in sessionStorage, so closing the browser (or the
// last hệ thống giám sát giao dịch và phát hiện gian lận tab) ends the session and reopening the site always asks for
// credentials. Open tabs share one session over a BroadcastChannel — hand-off to
// a new tab, refresh-token rotation, activity (idle timer) and logout — so a
// reload or a second tab does not force a new login.
import { ACCESS_TOKEN_KEY, API_BASE_URL, REFRESH_TOKEN_KEY } from './config.js';

const ACTIVITY_KEY = 'tmfd_last_activity';
const REASON_KEY = 'tmfd_logout_reason';

const store = (() => {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
})();

// Tokens persisted by older builds in localStorage must not keep a session alive.
try {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
} catch {
  /* ignore */
}

const channel = typeof BroadcastChannel !== 'undefined' ? new BroadcastChannel('tmfd-auth') : null;

let refreshInFlight = null;
const authListeners = new Set();
const activityListeners = new Set();
const sharedListeners = new Set();

function read(key) {
  try {
    return store ? store.getItem(key) : null;
  } catch {
    return null;
  }
}

function write(key, value) {
  try {
    if (!store) return;
    if (value == null) store.removeItem(key);
    else store.setItem(key, value);
  } catch {
    /* storage disabled — the session simply won't survive a reload */
  }
}

function notify(listeners) {
  listeners.forEach((fn) => {
    try {
      fn();
    } catch {
      /* ignore */
    }
  });
}

export function onAuthLost(listener) {
  authListeners.add(listener);
  return () => authListeners.delete(listener);
}

/** Fires when another tab reports user activity (keeps idle timers in step). */
export function onRemoteActivity(listener) {
  activityListeners.add(listener);
  return () => activityListeners.delete(listener);
}

/** Fires when another tab hands this tab a session it did not have. */
export function onSessionShared(listener) {
  sharedListeners.add(listener);
  return () => sharedListeners.delete(listener);
}

export function getAccessToken() {
  return read(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return read(REFRESH_TOKEN_KEY);
}

function storeTokens(access, refresh) {
  write(ACCESS_TOKEN_KEY, access);
  write(REFRESH_TOKEN_KEY, refresh);
}

export function setTokens(access, refresh) {
  storeTokens(access, refresh);
  markActivity(true);
  channel?.postMessage({ type: 'tokens', access, refresh, at: lastActivity() });
}

export function clearTokens({ broadcast = true } = {}) {
  storeTokens(null, null);
  write(ACTIVITY_KEY, null);
  if (broadcast) channel?.postMessage({ type: 'logout' });
}

/** Why the last session ended ('idle' | 'expired'); read once by the login page. */
export function setLogoutReason(reason) {
  write(REASON_KEY, reason);
}

export function takeLogoutReason() {
  const reason = read(REASON_KEY);
  write(REASON_KEY, null);
  return reason;
}

// Activity is written at most every 5 s and broadcast at most every 30 s.
let lastWrite = 0;
let lastBroadcast = 0;
export function markActivity(force = false) {
  const now = Date.now();
  if (!force && now - lastWrite < 5_000) return;
  lastWrite = now;
  write(ACTIVITY_KEY, String(now));
  if (channel && (force || now - lastBroadcast > 30_000)) {
    lastBroadcast = now;
    channel.postMessage({ type: 'activity', at: now });
  }
}

export function lastActivity() {
  const v = Number(read(ACTIVITY_KEY));
  return Number.isFinite(v) && v > 0 ? v : null;
}

let resolveReady = null;
if (channel) {
  channel.onmessage = (event) => {
    const msg = event.data || {};
    if (msg.type === 'request') {
      if (getAccessToken()) {
        channel.postMessage({ type: 'tokens', access: getAccessToken(), refresh: getRefreshToken(), at: lastActivity() });
      }
    } else if (msg.type === 'tokens' && msg.access && msg.refresh) {
      const hadSession = Boolean(getAccessToken());
      storeTokens(msg.access, msg.refresh);
      if (msg.at) write(ACTIVITY_KEY, String(msg.at));
      if (resolveReady) resolveReady();
      else if (!hadSession) notify(sharedListeners);
    } else if (msg.type === 'logout') {
      if (getAccessToken() || getRefreshToken()) {
        storeTokens(null, null);
        write(ACTIVITY_KEY, null);
        notify(authListeners);
      }
    } else if (msg.type === 'activity') {
      write(ACTIVITY_KEY, String(msg.at || Date.now()));
      notify(activityListeners);
    }
  };
}

// Resolves once this tab knows whether a session exists: immediately when it has
// tokens, otherwise after asking the other open hệ thống giám sát giao dịch và phát hiện gian lận tabs (≤ 300 ms).
export const sessionReady = new Promise((resolve) => {
  if (getAccessToken() || !channel) {
    resolve();
    return;
  }
  resolveReady = () => {
    resolveReady = null;
    resolve();
  };
  channel.postMessage({ type: 'request' });
  setTimeout(() => resolveReady && resolveReady(), 300);
});

export function isAuthenticated() {
  return Boolean(getAccessToken());
}

/** Decode the JWT payload for display only — the signature is NOT verified here. */
export function decodeAccessToken() {
  const token = getAccessToken();
  if (!token) return null;
  try {
    const part = token.split('.')[1];
    return JSON.parse(atob(part.replace(/-/g, '+').replace(/_/g, '/')));
  } catch {
    return null;
  }
}

export class ApiError extends Error {
  constructor(status, message, body) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

/** fetch() only rejects when no HTTP response arrived — API down, wrong port, or CORS. */
export function networkError() {
  return new ApiError(0, `Không kết nối được máy chủ API (${API_BASE_URL}). Kiểm tra backend đã chạy chưa.`);
}

function redirectToLogin(reason) {
  if (reason) setLogoutReason(reason);
  clearTokens();
  notify(authListeners);
  if (typeof window !== 'undefined' && !window.location.hash.startsWith('#/login')) {
    window.location.hash = '#/login';
  }
}

async function doRefresh() {
  const seen = getRefreshToken();
  const run = async () => {
    const refresh = getRefreshToken();
    if (!refresh) throw new ApiError(401, 'Chưa đăng nhập');
    // Another tab rotated the pair while we waited for the lock — reuse its tokens.
    if (refresh !== seen) return getAccessToken();
    let res;
    try {
      res = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refresh }),
      });
    } catch {
      throw networkError();
    }
    if (res.status === 401) {
      redirectToLogin('expired');
      throw new ApiError(401, 'Phiên đăng nhập đã hết hạn');
    }
    // 5xx: keep the session, just surface the error.
    if (!res.ok) throw await parseError(res);
    const data = await res.json();
    setTokens(data.access_token, data.refresh_token);
    return data.access_token;
  };
  // Refresh tokens are single-use (rotated server-side). Serialise refreshes across
  // tabs so two tabs never spend the same token and log each other out.
  if (typeof navigator !== 'undefined' && navigator.locks?.request) {
    return navigator.locks.request('tmfd-token-refresh', run);
  }
  return run();
}

/** Refresh the access token once, shared by every concurrent caller in this tab. */
export function refreshAccessToken() {
  refreshInFlight =
    refreshInFlight ||
    doRefresh().finally(() => {
      refreshInFlight = null;
    });
  return refreshInFlight;
}

async function parseError(res) {
  let detail = `${res.status} ${res.statusText}`;
  try {
    const data = await res.json();
    if (data && typeof data.detail === 'string') detail = data.detail;
    else if (Array.isArray(data?.detail) && data.detail[0]?.msg) detail = data.detail[0].msg;
    else if (data) detail = JSON.stringify(data);
    return new ApiError(res.status, detail, data);
  } catch {
    return new ApiError(res.status, detail);
  }
}

/**
 * request(path, { method, body, query, raw, signal, headers })
 * - `body` is JSON-encoded unless it is FormData
 * - `query` is an object → querystring (undefined/null/'' entries dropped)
 * - `raw: true` → resolve with the Response (for blobs); otherwise parse JSON / 204→null
 */
export async function request(path, options = {}) {
  const { method = 'GET', body, query, raw = false, signal, headers = {} } = options;

  let url = `${API_BASE_URL}${path}`;
  if (query && typeof query === 'object') {
    const qs = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value === undefined || value === null || value === '') continue;
      qs.append(key, value);
    }
    const str = qs.toString();
    if (str) url += `?${str}`;
  }

  const isForm = typeof FormData !== 'undefined' && body instanceof FormData;

  let sentToken = null;
  const send = async () => {
    const token = getAccessToken();
    sentToken = token;
    try {
      return await fetch(url, {
        method,
        signal,
        headers: {
          ...(isForm ? {} : body !== undefined ? { 'Content-Type': 'application/json' } : {}),
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          ...headers,
        },
        body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
      });
    } catch (err) {
      if (err?.name === 'AbortError') throw err;
      throw networkError();
    }
  };

  let res = await send();

  if (res.status === 401 && getRefreshToken()) {
    // Skip the refresh when a parallel request already swapped in a newer token.
    if (getAccessToken() === sentToken) await refreshAccessToken();
    res = await send();
  }

  if (!res.ok) {
    if (res.status === 401) redirectToLogin('expired');
    throw await parseError(res);
  }

  if (raw) return res;
  if (res.status === 204) return null;
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

/** Trigger a browser download of an authenticated binary endpoint. */
export async function download(path, filename) {
  const res = await request(path, { raw: true });
  const blob = await res.blob();
  const href = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}

