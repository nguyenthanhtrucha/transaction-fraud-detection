// Where the backend lives. Set VITE_API_BASE_URL in .env (see .env.example).
// There is no fallback to mock data — the console requires a running API.

const RAW_BASE = import.meta.env.VITE_API_BASE_URL;

if (!RAW_BASE) {
  // Fail loudly at boot rather than silently pointing at the dev-server origin.
  // eslint-disable-next-line no-console
  console.error(
    'VITE_API_BASE_URL is not set. Copy .env.example to .env and point it at the FastAPI backend.',
  );
}

export const API_BASE_URL = (RAW_BASE || 'http://localhost:8001').replace(/\/+$/, '');

export const WS_BASE_URL = (
  import.meta.env.VITE_WS_BASE_URL || API_BASE_URL
).replace(/^http/, 'ws').replace(/\/+$/, '');

// localStorage keys for the JWT pair.
export const ACCESS_TOKEN_KEY = 'tmfd_access_token';
export const REFRESH_TOKEN_KEY = 'tmfd_refresh_token';

