//
// `data-lucide` attributes. In this React app we bind to `lucide-react` instead and
// keep the exact same public API: <Icon name="bell-ring" size={16} strokeWidth={1.75}
// color="currentColor" title="…" style={…} />. `name` stays kebab-case, matching the
import React from 'react';
import * as Lucide from 'lucide-react';

const cache = new Map();

const ALIASES = {
  'clock-alert': 'Clock',
  'circle-slash': 'Ban',
  'chart-no-axes-column': 'BarChart3',
  radar: 'Radar',
  gavel: 'Gavel',
};

function resolve(name) {
  if (cache.has(name)) return cache.get(name);
  const key = ALIASES[name] || name;
  const pascal = String(key || '')
    .split(/[-_]/)
    .filter(Boolean)
    .map((s) => s[0].toUpperCase() + s.slice(1))
    .join('');
  const cmp = Lucide[pascal] || Lucide[pascal + 'Icon'] || Lucide.Circle;
  cache.set(name, cmp);
  return cmp;
}

export function Icon({ name, size = 16, strokeWidth = 1.75, color = 'currentColor', title, style }) {
  const Glyph = resolve(name);
  return (
    <span
      title={title}
      aria-hidden={title ? undefined : true}
      role={title ? 'img' : undefined}
      aria-label={title}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: size,
        height: size,
        color,
        flex: '0 0 auto',
        ...style,
      }}
    >
      <Glyph size={size} strokeWidth={strokeWidth} absoluteStrokeWidth aria-hidden="true" />
    </span>
  );
}

