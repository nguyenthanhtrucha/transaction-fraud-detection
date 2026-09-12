// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

const LEVELS = {
  low: {
    label: 'Thấp',
    fg: 'var(--risk-low-fg)',
    bg: 'var(--risk-low-bg)',
    bd: 'var(--risk-low-bd)',
    solid: 'var(--risk-low-solid)',
    icon: 'circle'
  },
  medium: {
    label: 'Trung bình',
    fg: 'var(--risk-med-fg)',
    bg: 'var(--risk-med-bg)',
    bd: 'var(--risk-med-bd)',
    solid: 'var(--risk-med-solid)',
    icon: 'alert-circle'
  },
  high: {
    label: 'Cao',
    fg: 'var(--risk-high-fg)',
    bg: 'var(--risk-high-bg)',
    bd: 'var(--risk-high-bd)',
    solid: 'var(--risk-high-solid)',
    icon: 'alert-triangle'
  },
  critical: {
    label: 'Nghiêm trọng',
    fg: 'var(--risk-crit-fg)',
    bg: 'var(--risk-crit-bg)',
    bd: 'var(--risk-crit-bd)',
    solid: 'var(--risk-crit-solid)',
    icon: 'shield-alert'
  }
};
function RiskBadge({
  level = 'low',
  size = 'md',
  variant = 'soft',
  showIcon = true,
  children,
  style
}) {
  const L = LEVELS[String(level).toLowerCase()] || LEVELS.low;
  const sm = size === 'sm';
  const solid = variant === 'solid';
  const dotOnly = variant === 'dot';
  if (dotOnly) {
    return /*#__PURE__*/React.createElement("span", {
      style: {
        display: 'inline-flex',
        alignItems: 'center',
        gap: 6,
        font: 'var(--type-body-sm)',
        color: 'var(--text-primary)',
        ...style
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        width: 8,
        height: 8,
        borderRadius: 2,
        background: L.solid,
        flex: '0 0 auto'
      }
    }), children || L.label);
  }
  return /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 4,
      height: sm ? 18 : 22,
      padding: sm ? '0 6px' : '0 8px',
      borderRadius: 'var(--radius-sm)',
      background: solid ? L.solid : L.bg,
      color: solid ? '#fff' : L.fg,
      border: 'var(--border-width) solid ' + (solid ? L.solid : L.bd),
      font: 'var(--fw-semibold) ' + (sm ? 'var(--text-2xs)' : 'var(--text-xs)') + '/1 var(--font-sans)',
      letterSpacing: '.02em',
      whiteSpace: 'nowrap',
      ...style
    }
  }, showIcon ? /*#__PURE__*/React.createElement(Icon, {
    name: L.icon,
    size: sm ? 11 : 12,
    strokeWidth: 2
  }) : null, children || L.label);
}

export { RiskBadge };

