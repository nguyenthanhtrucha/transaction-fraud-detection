// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function RuleParameterField({
  paramKey,
  label,
  value,
  unit,
  type = 'number',
  options = [],
  hint,
  currentValue,
  onChange,
  disabled,
  disabledReason,
  style
}) {
  const [focus, setFocus] = React.useState(false);
  const changed = currentValue != null && String(currentValue) !== String(value);
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 5,
      minWidth: 0,
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      alignItems: 'baseline',
      gap: 6,
      flexWrap: 'wrap'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1.2 var(--font-mono)',
      color: 'var(--text-primary)'
    }
  }, paramKey), label ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.2 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, label) : null), /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      height: 'var(--control-height)',
      padding: '0 8px',
      background: disabled ? 'var(--n-50)' : 'var(--surface-card)',
      border: 'var(--border-width) solid ' + (focus ? 'var(--accent)' : changed ? 'var(--warn-bd)' : 'var(--border-default)'),
      borderRadius: 'var(--radius-sm)',
      boxShadow: focus ? 'var(--ring-focus)' : 'none',
      transition: 'var(--transition-control)'
    },
    title: disabled ? disabledReason : undefined
  }, type === 'select' ? /*#__PURE__*/React.createElement("select", {
    value: value,
    disabled: disabled,
    onChange: onChange,
    onFocus: () => setFocus(true),
    onBlur: () => setFocus(false),
    style: {
      flex: 1,
      minWidth: 0,
      appearance: 'none',
      border: 'none',
      outline: 'none',
      background: 'transparent',
      font: 'var(--fw-medium) var(--text-sm)/1.3 var(--font-mono)',
      color: 'var(--text-primary)',
      cursor: disabled ? 'not-allowed' : 'pointer'
    }
  }, options.map(o => /*#__PURE__*/React.createElement("option", {
    key: o,
    value: o
  }, o))) : /*#__PURE__*/React.createElement("input", {
    type: type,
    value: value,
    disabled: disabled,
    onChange: onChange,
    onFocus: () => setFocus(true),
    onBlur: () => setFocus(false),
    style: {
      flex: 1,
      minWidth: 0,
      border: 'none',
      outline: 'none',
      background: 'transparent',
      font: 'var(--fw-medium) var(--text-sm)/1.3 var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)'
    }
  }), unit ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-mono)',
      color: 'var(--text-faint)',
      whiteSpace: 'nowrap'
    }
  }, unit) : null), changed ? /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 4,
      font: 'var(--fw-regular) var(--text-xs)/1.35 var(--font-sans)',
      color: 'var(--warn-fg)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "pencil",
    size: 11
  }), "\u0110ang s\u1EEDa \xB7 gi\xE1 tr\u1ECB hi\u1EC7n h\xE0nh: ", /*#__PURE__*/React.createElement("span", {
    style: {
      fontFamily: 'var(--font-mono)'
    }
  }, String(currentValue))) : hint ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.35 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, hint) : null);
}

export { RuleParameterField };

