// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function Switch({
  checked,
  onChange,
  label,
  description,
  disabled,
  size = 'md',
  style
}) {
  const wpx = size === 'sm' ? 30 : 36,
    hpx = size === 'sm' ? 17 : 20,
    knob = hpx - 5;
  return /*#__PURE__*/React.createElement("label", {
    style: {
      display: 'inline-flex',
      alignItems: description ? 'flex-start' : 'center',
      gap: 10,
      cursor: disabled ? 'not-allowed' : 'pointer',
      opacity: disabled ? .5 : 1,
      ...style
    }
  }, /*#__PURE__*/React.createElement("button", {
    type: "button",
    role: "switch",
    "aria-checked": !!checked,
    disabled: disabled,
    onClick: e => onChange && onChange(!checked, e),
    style: {
      position: 'relative',
      width: wpx,
      height: hpx,
      flex: '0 0 auto',
      marginTop: description ? 2 : 0,
      padding: 0,
      borderRadius: 'var(--radius-pill)',
      cursor: 'inherit',
      border: 'var(--border-width) solid ' + (checked ? 'var(--accent)' : 'var(--border-strong)'),
      background: checked ? 'var(--accent)' : 'var(--n-200)',
      transition: 'var(--transition-control)'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      position: 'absolute',
      top: 1.5,
      left: checked ? wpx - knob - 4 : 1.5,
      width: knob,
      height: knob,
      borderRadius: '50%',
      background: '#fff',
      boxShadow: 'var(--shadow-1)',
      transition: 'left var(--dur-fast) var(--ease-standard)'
    }
  })), label ? /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 2
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-primary)'
    }
  }, label), description ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, description) : null) : null);
}

export { Switch };

