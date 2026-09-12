import React from 'react';
import { Toast, ToastStack, Button, RiskBadge } from '../components/index.js';

// Realtime alert notice. Every alert in the notice is a direct link: clicking it
// opens that alert so the analyst can act immediately. The primary button opens
// the newest one; "Hàng đợi" jumps to the (already live-updated) queue.
// `items` is newest-first: [{ id, code, score, level }]; `total` counts every alert
// received since the notice was last cleared (items keeps only the latest few).
const SHOWN = 3;

function fmtScore(score) {
  const n = Number(score);
  if (!Number.isFinite(n)) return '—';
  return Number.isInteger(n) ? String(n) : n.toFixed(2);
}

export default function RealtimeToast({ items = [], total = 0, onOpen, onViewQueue, onDismiss }) {
  if (!items.length) return null;

  const newest = items[0];
  const more = Math.max(0, total - SHOWN);

  return (
    <ToastStack position="bottom-right">
      <Toast
        tone="info"
        icon="bell-ring"
        title={total === 1 ? '1 cảnh báo mới' : `${total} cảnh báo mới`}
        onDismiss={onDismiss}
        action={
          <span style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <Button size="sm" variant="primary" icon="arrow-up-right" onClick={() => onOpen(newest.id)}>
              Xử lý cảnh báo mới nhất
            </Button>
            <Button size="sm" variant="ghost" onClick={onViewQueue}>
              Xem tất cả
            </Button>
          </span>
        }
      >
        <span style={{ display: 'flex', flexDirection: 'column', gap: 2, marginTop: 4 }}>
          {items.slice(0, SHOWN).map((it) => (
            <button
              key={it.id}
              type="button"
              onClick={() => onOpen(it.id)}
              title="Mở cảnh báo"
              style={{
                display: 'grid',
                gridTemplateColumns: '150px 1fr auto',
                alignItems: 'center',
                gap: 10,
                width: '100%',
                padding: '5px 6px',
                margin: '0 -6px',
                border: 'none',
                borderRadius: 'var(--radius-xs)',
                background: 'transparent',
                cursor: 'pointer',
                textAlign: 'left',
              }}
              onMouseEnter={(e) => { e.currentTarget.style.background = 'var(--surface-hover)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
            >
              <span style={{ font: '500 12px/1 var(--font-mono)', color: 'var(--text-primary)' }}>
                {it.code || '—'}
              </span>
              <span>{it.level ? <RiskBadge level={it.level} size="sm" variant="dot" /> : null}</span>
              <span
                style={{
                  font: '600 12px/1 var(--font-mono)',
                  fontVariantNumeric: 'tabular-nums',
                  color: 'var(--text-primary)',
                }}
              >
                {fmtScore(it.score)}
              </span>
            </button>
          ))}
          {more > 0 && (
            <span style={{ font: '400 11px/1.4 var(--font-sans)', color: 'var(--text-muted)', marginTop: 2 }}>
              và {more} cảnh báo khác đã có trong hàng đợi
            </span>
          )}
        </span>
      </Toast>
    </ToastStack>
  );
}

