// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

const TONES = {
  neutral: ['var(--n-600)', 'var(--n-100)', 'var(--n-200)'],
  accent: ['var(--info-fg)', 'var(--info-bg)', 'var(--info-bd)'],
  success: ['var(--ok-fg)', 'var(--ok-bg)', 'var(--ok-bd)'],
  warning: ['var(--warn-fg)', 'var(--warn-bg)', 'var(--warn-bd)'],
  danger: ['var(--danger-fg)', 'var(--danger-bg)', 'var(--danger-bd)'],
  purple: ['var(--purple-fg)', 'var(--purple-bg)', 'var(--purple-bd)']
};
function Badge({
  children,
  tone = 'neutral',
  icon,
  dot,
  size = 'md',
  mono,
  style
}) {
  const [fg, bg, bd] = TONES[tone] || TONES.neutral;
  const sm = size === 'sm';
  return /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: dot ? 5 : 4,
      height: sm ? 18 : 22,
      padding: sm ? '0 6px' : '0 8px',
      borderRadius: 'var(--radius-sm)',
      background: bg,
      color: fg,
      border: 'var(--border-width) solid ' + bd,
      font: mono ? 'var(--fw-medium) ' + (sm ? 'var(--text-2xs)' : 'var(--text-xs)') + '/1 var(--font-mono)' : 'var(--fw-medium) ' + (sm ? 'var(--text-2xs)' : 'var(--text-xs)') + '/1 var(--font-sans)',
      whiteSpace: 'nowrap',
      ...style
    }
  }, dot ? /*#__PURE__*/React.createElement("span", {
    style: {
      width: 6,
      height: 6,
      borderRadius: '50%',
      background: fg,
      opacity: .85
    }
  }) : null, icon ? /*#__PURE__*/React.createElement(Icon, {
    name: icon,
    size: sm ? 11 : 12
  }) : null, children);
}

export { Badge };

