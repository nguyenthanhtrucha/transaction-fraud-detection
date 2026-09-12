// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

const PRESETS = ['24 giờ qua', '7 ngày qua', '30 ngày qua', 'Tuỳ chọn'];
const dateStyle = {
  height: 'var(--control-height-sm)',
  padding: '0 8px',
  font: 'var(--fw-regular) var(--text-xs)/1 var(--font-mono)',
  color: 'var(--text-primary)',
  background: 'var(--surface-card)',
  border: 'var(--border-width) solid var(--border-default)',
  borderRadius: 'var(--radius-control)',
  outline: 'none'
};
function DateRange({
  preset = '24 giờ qua',
  from,
  to,
  onPresetChange,
  onFromChange,
  onToChange,
  presets = PRESETS,
  label,
  style
}) {
  const custom = preset === 'Tuỳ chọn';
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 5,
      ...style
    }
  }, label ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1.2 var(--font-sans)',
      color: 'var(--text-secondary)'
    }
  }, label) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      flexWrap: 'wrap'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      position: 'relative',
      display: 'flex',
      alignItems: 'center'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "calendar",
    size: 13,
    color: "var(--text-faint)",
    style: {
      position: 'absolute',
      left: 8,
      pointerEvents: 'none'
    }
  }), /*#__PURE__*/React.createElement("select", {
    value: preset,
    onChange: e => onPresetChange && onPresetChange(e.target.value),
    style: {
      appearance: 'none',
      height: 'var(--control-height-sm)',
      padding: '0 24px 0 26px',
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-primary)',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-control)',
      cursor: 'pointer',
      outline: 'none'
    }
  }, presets.map(p => /*#__PURE__*/React.createElement("option", {
    key: p,
    value: p
  }, p))), /*#__PURE__*/React.createElement(Icon, {
    name: "chevron-down",
    size: 13,
    color: "var(--text-faint)",
    style: {
      position: 'absolute',
      right: 7,
      pointerEvents: 'none'
    }
  })), custom ? /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("input", {
    type: "date",
    value: from || '',
    onChange: onFromChange,
    style: dateStyle
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, "\u2192"), /*#__PURE__*/React.createElement("input", {
    type: "date",
    value: to || '',
    onChange: onToChange,
    style: dateStyle
  })) : null));
}

export { DateRange };

