// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function KpiStat({
  label,
  value,
  unit,
  delta,
  deltaDirection,
  caption,
  tone = 'neutral',
  href,
  onClick,
  style
}) {
  const [hover, setHover] = React.useState(false);
  const clickable = !!(href || onClick);
  const accent = {
    neutral: 'var(--border-subtle)',
    danger: 'var(--danger-bd)',
    warning: 'var(--warn-bd)',
    success: 'var(--ok-bd)'
  }[tone] || 'var(--border-subtle)';
  const valueColor = {
    neutral: 'var(--text-primary)',
    danger: 'var(--danger-fg)',
    warning: 'var(--warn-fg)',
    success: 'var(--ok-fg)'
  }[tone] || 'var(--text-primary)';
  const dir = deltaDirection || (delta && String(delta).trim().startsWith('-') ? 'down' : 'up');
  const El = href ? 'a' : onClick ? 'button' : 'div';
  return /*#__PURE__*/React.createElement(El, {
    href: href,
    onClick: onClick,
    type: onClick ? 'button' : undefined,
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 6,
      textAlign: 'left',
      padding: '12px 14px',
      minWidth: 0,
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid ' + (clickable && hover ? 'var(--border-strong)' : accent),
      borderRadius: 'var(--radius-panel)',
      boxShadow: clickable && hover ? 'var(--shadow-1)' : 'none',
      cursor: clickable ? 'pointer' : 'default',
      textDecoration: 'none',
      transition: 'var(--transition-control)',
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      font: 'var(--fw-semibold) var(--text-2xs)/1 var(--font-sans)',
      letterSpacing: 'var(--track-label)',
      textTransform: 'uppercase',
      color: 'var(--text-muted)'
    }
  }, label, clickable ? /*#__PURE__*/React.createElement(Icon, {
    name: "arrow-right",
    size: 11,
    color: hover ? 'var(--accent)' : 'var(--text-faint)'
  }) : null), /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      alignItems: 'baseline',
      gap: 5
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-semibold) var(--text-4xl)/1 var(--font-sans)',
      letterSpacing: 'var(--track-display)',
      color: valueColor,
      fontVariantNumeric: 'tabular-nums'
    }
  }, value), unit ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-sm)/1 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, unit) : null, delta ? /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 2,
      marginLeft: 2,
      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-mono)',
      color: dir === 'down' ? 'var(--ok-fg)' : 'var(--text-secondary)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: dir === 'down' ? 'arrow-down-right' : 'arrow-up-right',
    size: 12
  }), delta) : null), caption ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, caption) : null);
}

export { KpiStat };

