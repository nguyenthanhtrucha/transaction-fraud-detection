// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function Breadcrumb({
  items = [],
  onNavigate,
  style
}) {
  return /*#__PURE__*/React.createElement("nav", {
    "aria-label": "Đường dẫn",
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 5,
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-muted)',
      flexWrap: 'wrap',
      ...style
    }
  }, items.map((it, i) => {
    const last = i === items.length - 1;
    return /*#__PURE__*/React.createElement("span", {
      key: i,
      style: {
        display: 'inline-flex',
        alignItems: 'center',
        gap: 5
      }
    }, last || !it.href && !onNavigate ? /*#__PURE__*/React.createElement("span", {
      style: {
        color: last ? 'var(--text-secondary)' : undefined,
        fontFamily: it.mono ? 'var(--font-mono)' : undefined
      }
    }, it.label) : /*#__PURE__*/React.createElement("button", {
      type: "button",
      onClick: () => onNavigate && onNavigate(it, i),
      style: {
        background: 'none',
        border: 'none',
        padding: 0,
        cursor: 'pointer',
        font: 'inherit',
        color: 'var(--text-link)'
      }
    }, it.label), last ? null : /*#__PURE__*/React.createElement(Icon, {
      name: "chevron-right",
      size: 12,
      color: "var(--text-faint)"
    }));
  }));
}

export { Breadcrumb };

