// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
function Select({
  label,
  hint,
  options = [],
  size = 'md',
  value,
  onChange,
  id,
  style,
  wrapperStyle,
  ...rest
}) {
  const [focus, setFocus] = React.useState(false);
  const uid = React.useMemo(() => id || 'sel-' + Math.random().toString(36).slice(2, 7), [id]);
  const h = size === 'sm' ? 28 : size === 'lg' ? 40 : 34;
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
      position: 'relative',
      display: 'flex',
      alignItems: 'center'
    }
  }, /*#__PURE__*/React.createElement("select", _extends({
    id: uid,
    value: value,
    onChange: onChange,
    onFocus: () => setFocus(true),
    onBlur: () => setFocus(false),
    style: {
      appearance: 'none',
      width: '100%',
      height: h,
      padding: '0 26px 0 9px',
      font: 'var(--fw-regular) ' + (size === 'sm' ? 'var(--text-xs)' : 'var(--text-sm)') + '/1 var(--font-sans)',
      color: 'var(--text-primary)',
      background: rest.disabled ? 'var(--n-50)' : 'var(--surface-card)',
      border: 'var(--border-width) solid ' + (focus ? 'var(--accent)' : 'var(--border-default)'),
      borderRadius: 'var(--radius-control)',
      boxShadow: focus ? 'var(--ring-focus)' : 'none',
      cursor: rest.disabled ? 'not-allowed' : 'pointer',
      outline: 'none',
      transition: 'var(--transition-control)',
      ...style
    }
  }, rest), options.map(o => {
    const opt = typeof o === 'string' ? {
      value: o,
      label: o
    } : o;
    return /*#__PURE__*/React.createElement("option", {
      key: opt.value,
      value: opt.value
    }, opt.label);
  })), /*#__PURE__*/React.createElement(Icon, {
    name: "chevron-down",
    size: 14,
    color: "var(--text-faint)",
    style: {
      position: 'absolute',
      right: 7,
      pointerEvents: 'none'
    }
  })), hint ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.35 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, hint) : null);
}

export { Select };

