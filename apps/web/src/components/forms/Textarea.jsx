// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
function Textarea({
  label,
  hint,
  error,
  required,
  rows = 3,
  id,
  style,
  wrapperStyle,
  ...rest
}) {
  const [focus, setFocus] = React.useState(false);
  const uid = React.useMemo(() => id || 'ta-' + Math.random().toString(36).slice(2, 7), [id]);
  const bd = error ? 'var(--danger-solid)' : focus ? 'var(--accent)' : 'var(--border-default)';
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 5,
      minWidth: 0,
      ...wrapperStyle
    }
  }, label ? /*#__PURE__*/React.createElement("label", {
    htmlFor: uid,
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1.2 var(--font-sans)',
      color: 'var(--text-secondary)'
    }
  }, label, required ? /*#__PURE__*/React.createElement("span", {
    style: {
      color: 'var(--danger-fg)'
    }
  }, " *") : null) : null, /*#__PURE__*/React.createElement("textarea", _extends({
    id: uid,
    rows: rows,
    onFocus: () => setFocus(true),
    onBlur: () => setFocus(false),
    style: {
      width: '100%',
      resize: 'vertical',
      padding: '8px 10px',
      font: 'var(--type-body-sm)',
      color: 'var(--text-primary)',
      background: rest.disabled ? 'var(--n-50)' : 'var(--surface-card)',
      border: 'var(--border-width) solid ' + bd,
      borderRadius: 'var(--radius-control)',
      boxShadow: focus ? error ? 'var(--ring-danger)' : 'var(--ring-focus)' : 'none',
      outline: 'none',
      transition: 'var(--transition-control)',
      ...style
    }
  }, rest)), error || hint ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.35 var(--font-sans)',
      color: error ? 'var(--danger-fg)' : 'var(--text-muted)'
    }
  }, error || hint) : null);
}

export { Textarea };

