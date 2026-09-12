import React, { useEffect, useRef, useState } from 'react';
import { Icon } from '../components/core/Icon';

// Dashboard overview tile: icon chip + label, a large animated number, one caption.
// Each tile carries a colour family (cell.color → --tile-* token) that tints the
// icon chip, a corner glow, a faint watermark icon and the bottom hairline. Tokens
// switch with the theme, so the same tile works on light and dark grounds.
const FAMILIES = ['red', 'orange', 'amber', 'green', 'teal', 'blue', 'purple', 'slate'];
const TONE_COLOR = { danger: 'red', warning: 'orange', caution: 'amber', success: 'green', accent: 'green', neutral: 'slate' };
// Number colour: tinted only when the tile's tone asks for attention.
const TONE_FG = {
  danger: 'var(--danger-solid)',
  warning: 'var(--risk-high-solid)',
  caution: 'var(--risk-med-solid)',
  success: 'var(--accent)',
  accent: 'var(--accent)',
};
const mix = (color, pct, base = 'transparent') => `color-mix(in srgb, ${color} ${pct}%, ${base})`;

function parseNumber(value) {
  const s = String(value ?? '').trim();
  if (!/^-?\d+(\.\d+)?$/.test(s)) return null;
  return { n: Number(s), decimals: s.includes('.') ? s.split('.')[1].length : 0 };
}

function useCountUp(value, duration = 800) {
  const parsed = parseNumber(value);
  const target = parsed ? parsed.n : null;
  const [shown, setShown] = useState(target ?? 0);
  const from = useRef(0);

  useEffect(() => {
    if (target == null) return undefined;
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (reduce) {
      setShown(target);
      from.current = target;
      return undefined;
    }
    const start = performance.now();
    const origin = from.current;
    let raf;
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(origin + (target - origin) * eased);
      if (t < 1) raf = requestAnimationFrame(tick);
      else from.current = target;
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);

  if (!parsed) return value;
  return shown.toLocaleString('en-US', {
    minimumFractionDigits: parsed.decimals,
    maximumFractionDigits: parsed.decimals,
  });
}

export function KpiCell({ cell }) {
  const display = useCountUp(cell.value);
  const numeric = parseNumber(cell.value) != null;
  const family = FAMILIES.includes(cell.color) ? cell.color : TONE_COLOR[cell.tone] || 'slate';
  const fg = `var(--tile-${family})`;
  const icon = cell.icon || 'activity';
  const numberColor = TONE_FG[cell.tone] || 'var(--text-primary)';

  return (
    <div
      className="kpi-cell"
      style={{
        position: 'relative',
        overflow: 'hidden',
        display: 'flex',
        flexDirection: 'column',
        gap: 14,
        minWidth: 0,
        minHeight: 172,
        padding: '22px 24px 22px',
        border: '1px solid var(--border-subtle)',
        borderRadius: 'var(--radius-panel)',
        background: `radial-gradient(120% 105% at 100% 0%, ${mix(fg, 18)} 0%, transparent 55%), linear-gradient(165deg, var(--surface-card) 40%, ${mix(fg, 10, 'var(--surface-card)')} 150%)`,
        boxShadow: 'var(--tile-shadow)',
      }}
    >
      {/* Watermark glyph, bottom-right. */}
      <span
        aria-hidden="true"
        style={{ position: 'absolute', right: -20, bottom: -26, color: fg, opacity: 0.08, pointerEvents: 'none' }}
      >
        <Icon name={icon} size={124} strokeWidth={1.4} />
      </span>

      <div style={{ position: 'relative', display: 'flex', alignItems: 'center', gap: 12, minWidth: 0 }}>
        <span
          style={{
            width: 40,
            height: 40,
            flex: '0 0 auto',
            borderRadius: 12,
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: mix(fg, 14),
            color: fg,
            boxShadow: `inset 0 0 0 1px ${mix(fg, 24)}`,
          }}
        >
          <Icon name={icon} size={20} strokeWidth={2} />
        </span>
        <span style={{ font: '600 15px/1.3 var(--font-sans)', color: 'var(--text-secondary)', minWidth: 0 }}>
          {cell.label}
        </span>
      </div>

      <span style={{ position: 'relative', display: 'flex', alignItems: 'baseline', gap: 10 }}>
        {!numeric && cell.value !== '—' && (
          <span className="kpi-pulse" style={{ background: TONE_FG[cell.tone] || fg }} />
        )}
        <span
          style={{
            fontWeight: 700,
            fontSize: numeric ? 52 : 28,
            lineHeight: numeric ? 1 : 1.2,
            fontFamily: 'var(--font-sans)',
            fontVariantNumeric: 'tabular-nums',
            letterSpacing: '-.02em',
            color: numeric ? numberColor : TONE_FG[cell.tone] || 'var(--text-primary)',
          }}
        >
          {display}
        </span>
        {cell.unit && (
          <span style={{ font: '500 15px/1 var(--font-sans)', color: 'var(--text-muted)' }}>{cell.unit}</span>
        )}
      </span>

      {cell.caption && (
        <span style={{ position: 'relative', font: '400 14px/1.4 var(--font-sans)', color: 'var(--text-muted)' }}>
          {cell.caption}
        </span>
      )}

      {/* Hairline in the tile's colour, fading to the right. */}
      <span
        aria-hidden="true"
        style={{
          position: 'absolute',
          left: 24,
          right: 24,
          bottom: 0,
          height: 3,
          borderRadius: 3,
          background: `linear-gradient(90deg, ${fg} 0%, transparent 85%)`,
          opacity: 0.6,
        }}
      />
    </div>
  );
}

// Live clock for the dashboard overview header: "14:32:07 — 07/09/2026".
export function LiveClock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);
  const pad = (n) => String(n).padStart(2, '0');
  const text = `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())} — ${pad(now.getDate())}/${pad(now.getMonth() + 1)}/${now.getFullYear()}`;
  return (
    <span style={{ font: '400 15px/1 var(--font-sans)', fontVariantNumeric: 'tabular-nums', color: 'var(--text-muted)' }}>
      {text}
    </span>
  );
}

