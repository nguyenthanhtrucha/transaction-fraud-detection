// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
function Input({
  label,
  hint,
  error,
  icon,
  suffix,
  size = 'md',
  mono,
  id,
  style,
  wrapperStyle,
  ...rest
}) {
  const [focus, setFocus] = React.useState(false);
  const uid = React.useMemo(() => id || 'in-' + Math.random().toString(36).slice(2, 7), [id]);
  const h = size === 'sm' ? 28 : size === 'lg' ? 40 : 34;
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
  }, label) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      height: h,
      padding: '0 8px',
      background: rest.disabled ? 'var(--n-50)' : 'var(--surface-card)',
      border: 'var(--border-width) solid ' + bd,
      borderRadius: 'var(--radius-control)',
      boxShadow: focus ? error ? 'var(--ring-danger)' : 'var(--ring-focus)' : 'none',
      transition: 'var(--transition-control)',
      minWidth: 0
    }
  }, icon ? /*#__PURE__*/React.createElement(Icon, {
    name: icon,
    size: size === 'sm' ? 13 : 15,
    color: "var(--text-faint)"
  }) : null, /*#__PURE__*/React.createElement("input", _extends({
    id: uid,
    onFocus: () => setFocus(true),
    onBlur: () => setFocus(false),
    style: {
      flex: 1,
      minWidth: 0,
      border: 'none',
      outline: 'none',
      background: 'transparent',
      color: 'var(--text-primary)',
      font: mono ? 'var(--fw-regular) var(--text-sm)/1.3 var(--font-mono)' : 'var(--fw-regular) ' + (size === 'sm' ? 'var(--text-xs)' : 'var(--text-sm)') + '/1.3 var(--font-sans)',
      ...style
    }
  }, rest)), suffix ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-faint)',
      whiteSpace: 'nowrap'
    }
  }, suffix) : null), error || hint ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.35 var(--font-sans)',
      color: error ? 'var(--danger-fg)' : 'var(--text-muted)'
    }
  }, error || hint) : null);
}

export { Input };

