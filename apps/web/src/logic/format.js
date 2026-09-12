// Formatting + integrity helpers.

export function fmtSize(bytes) {
  if (bytes == null) return '—';
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(0) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

// Client-side SHA-256 for evidence chain-of-custody preview before upload.
export async function hashFile(file) {
  if (!window.crypto || !crypto.subtle) return null;
  const buf = await file.arrayBuffer();
  const digest = await crypto.subtle.digest('SHA-256', buf);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

/** ISO timestamp → "2026-09-08 05:32 UTC" (absolute, UTC, per the content rules). */
export function fmtDateTime(value) {
  if (!value) return '—';
  const d = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const iso = d.toISOString();
  return `${iso.slice(0, 10)} ${iso.slice(11, 16)} UTC`;
}

export function fmtDate(value) {
  if (!value) return '—';
  const d = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toISOString().slice(0, 10);
}

/** ("48200000.00", "VND") → "48.200.000 VND" (đồng không có phần lẻ); ngoại tệ giữ 2 số lẻ. */
export function fmtMoney(amount, currency) {
  if (amount == null || amount === '') return '—';
  const n = typeof amount === 'number' ? amount : Number(amount);
  if (Number.isNaN(n)) return `${amount}${currency ? ' ' + currency : ''}`;
  const digits = !currency || currency === 'VND' ? 0 : 2;
  const s = n.toLocaleString('vi-VN', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return currency ? `${s} ${currency}` : s;
}

export function fmtScore(value) {
  if (value == null) return null;
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isNaN(n) ? null : Math.round(n * 100) / 100;
}

export function riskKey(level) {
  return level ? String(level).toLowerCase() : 'low';
}

export function pct(value) {
  if (value == null) return '—';
  return `${Math.round(value * 100)}%`;
}

