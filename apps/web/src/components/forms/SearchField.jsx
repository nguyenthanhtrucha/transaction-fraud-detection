// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function SearchField({
  value,
  onChange,
  onClear,
  onSubmit,
  placeholder = 'Tìm kiếm',
  size = 'sm',
  width = 280,
  hint,
  style
}) {
  const [focus, setFocus] = React.useState(false);
  const h = size === 'sm' ? 'var(--control-height-sm)' : 'var(--control-height)';
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 4,
      ...style
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      width,
      height: h,
      padding: '0 8px',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid ' + (focus ? 'var(--accent)' : 'var(--border-default)'),
      borderRadius: 'var(--radius-control)',
      boxShadow: focus ? 'var(--ring-focus)' : 'none',
      transition: 'var(--transition-control)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "search",
    size: 14,
    color: "var(--text-faint)"
  }), /*#__PURE__*/React.createElement("input", {
    value: value,
    onChange: onChange,
    placeholder: placeholder,
    onFocus: () => setFocus(true),
    onBlur: () => setFocus(false),
    onKeyDown: e => {
      if (e.key === 'Enter' && onSubmit) onSubmit(e.target.value);
    },
    style: {
      flex: 1,
      minWidth: 0,
      border: 'none',
      outline: 'none',
      background: 'transparent',
      color: 'var(--text-primary)',
      font: 'var(--fw-regular) var(--text-sm)/1.3 var(--font-sans)'
    }
  }), value ? /*#__PURE__*/React.createElement("button", {
    type: "button",
    "aria-label": "Xo\xE1 t\u1EEB kho\xE1",
    onClick: onClear,
    style: {
      display: 'inline-flex',
      border: 'none',
      background: 'transparent',
      padding: 2,
      cursor: 'pointer',
      color: 'var(--text-faint)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "x",
    size: 13
  })) : null), hint ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.35 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, hint) : null);
}

export { SearchField };

