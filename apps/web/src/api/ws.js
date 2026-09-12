// Realtime event stream (new alerts, alert/case state changes).
// The backend authenticates the WebSocket via a ?token= query param because
// browsers cannot set headers on the handshake.
import { WS_BASE_URL } from './config.js';
import { getAccessToken, refreshAccessToken } from './http.js';

// Close code the backend sends when the handshake token is expired/invalid.
const CLOSE_TOKEN_REJECTED = 4401;

/**
 * connectAlertStream(onEvent) → disconnect()
 * onEvent receives parsed messages: { type: 'transaction.created' |
 * 'transaction.updated' | 'alert.created' | 'alert.updated' | 'case.opened' |
 * 'case.updated' | 'ping', ... }. `alert.created` carries `alert_id` when the
 * worker knows it, so the UI can open the new alert directly. Auto-reconnects
 * with backoff.
 */
export function connectAlertStream(onEvent) {
  let socket = null;
  let closedByCaller = false;
  let attempt = 0;
  let reconnectTimer = null;

  const open = () => {
    const token = getAccessToken();
    if (!token) {
      reconnectTimer = setTimeout(open, 2000);
      return;
    }
    try {
      socket = new WebSocket(`${WS_BASE_URL}/ws/alerts?token=${encodeURIComponent(token)}`);
    } catch {
      scheduleReconnect();
      return;
    }

    socket.onopen = () => {
      attempt = 0;
    };
    socket.onmessage = (evt) => {
      let data;
      try {
        data = JSON.parse(evt.data);
      } catch {
        return;
      }
      if (data && data.type && data.type !== 'ping') onEvent(data);
    };
    socket.onclose = (evt) => {
      if (closedByCaller) return;
      if (evt.code === CLOSE_TOKEN_REJECTED) {
        // Access token expired between HTTP calls — refresh it before reconnecting.
        refreshAccessToken().catch(() => {}).finally(scheduleReconnect);
        return;
      }
      scheduleReconnect();
    };
    socket.onerror = () => {
      try {
        socket.close();
      } catch {
        /* ignore */
      }
    };
  };

  const scheduleReconnect = () => {
    if (closedByCaller) return;
    attempt += 1;
    const delay = Math.min(30000, 1000 * 2 ** Math.min(attempt, 5));
    reconnectTimer = setTimeout(open, delay);
  };

  open();

  return () => {
    closedByCaller = true;
    if (reconnectTimer) clearTimeout(reconnectTimer);
    if (socket) {
      try {
        socket.close();
      } catch {
        /* ignore */
      }
    }
  };
}

