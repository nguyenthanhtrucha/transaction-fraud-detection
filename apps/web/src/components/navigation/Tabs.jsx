// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function Tabs({
  tabs = [],
  activeId,
  onChange,
  variant = 'underline',
  style
}) {
  const seg = variant === 'segmented';
  return /*#__PURE__*/React.createElement("div", {
    role: "tablist",
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: seg ? 2 : 'var(--space-6)',
      padding: seg ? 2 : 0,
      background: seg ? 'var(--surface-sunken)' : 'transparent',
      border: seg ? 'var(--border-width) solid var(--border-subtle)' : 'none',
      borderBottom: seg ? undefined : 'var(--border-width) solid var(--border-default)',
      borderRadius: seg ? 'var(--radius-md)' : 0,
      ...style
    }
  }, tabs.map(t => /*#__PURE__*/React.createElement(Tab, {
    key: t.id,
    tab: t,
    active: t.id === activeId,
    seg: seg,
    onChange: onChange
  })));
}
function Tab({
  tab,
  active,
  seg,
  onChange
}) {
  const [hover, setHover] = React.useState(false);
  return /*#__PURE__*/React.createElement("button", {
    type: "button",
    role: "tab",
    "aria-selected": active,
    onClick: () => onChange && onChange(tab.id),
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      height: seg ? 26 : 34,
      padding: seg ? '0 10px' : '0 1px',
      border: 'none',
      cursor: 'pointer',
      background: seg ? active ? 'var(--surface-card)' : hover ? 'var(--surface-hover)' : 'transparent' : 'transparent',
      borderRadius: seg ? 'var(--radius-sm)' : 0,
      boxShadow: seg ? active ? 'var(--shadow-1)' : 'none' : active ? 'inset 0 -2px 0 var(--accent)' : hover ? 'inset 0 -2px 0 var(--border-strong)' : 'none',
      color: active ? seg ? 'var(--text-primary)' : 'var(--accent)' : 'var(--text-secondary)',
      font: (active ? 'var(--fw-semibold)' : 'var(--fw-medium)') + ' var(--text-sm)/1 var(--font-sans)',
      transition: 'var(--transition-control)',
      whiteSpace: 'nowrap'
    }
  }, tab.icon ? /*#__PURE__*/React.createElement(Icon, {
    name: tab.icon,
    size: 14
  }) : null, tab.label, tab.count != null ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-2xs)/1 var(--font-mono)',
      color: active ? 'inherit' : 'var(--text-faint)',
      fontVariantNumeric: 'tabular-nums'
    }
  }, tab.count) : null);
}

export { Tabs };

