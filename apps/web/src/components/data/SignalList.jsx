// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function SignalList({
  items = [],
  title = 'Tín hiệu hỗ trợ',
  note,
  columns = 1,
  style
}) {
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 8,
      ...style
    }
  }, title ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-label)',
      letterSpacing: 'var(--track-label)',
      textTransform: 'uppercase',
      color: 'var(--text-muted)'
    }
  }, title) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'grid',
      gridTemplateColumns: 'repeat(' + columns + ',minmax(0,1fr))',
      gap: 6
    }
  }, items.map((s, i) => /*#__PURE__*/React.createElement("div", {
    key: s.code || i,
    style: {
      display: 'grid',
      gridTemplateColumns: 'auto minmax(0,1fr) auto',
      alignItems: 'center',
      gap: 8,
      padding: '6px 8px',
      background: 'var(--n-25)',
      border: 'var(--border-width) solid var(--border-subtle)',
      borderRadius: 'var(--radius-sm)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: s.icon || 'radio',
    size: 13,
    color: "var(--text-faint)"
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      minWidth: 0,
      display: 'flex',
      flexDirection: 'column'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-secondary)'
    }
  }, s.label), s.code ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) 11px/1.3 var(--font-mono)',
      color: 'var(--text-faint)'
    }
  }, s.code) : null), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1.4 var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)',
      textAlign: 'right'
    }
  }, s.value)))), note === false ? null : /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.5 var(--font-sans)',
      color: 'var(--text-muted)',
      textWrap: 'pretty'
    }
  }, note || 'Tín hiệu hỗ trợ là dữ kiện quan sát được, không phải quy tắc giám sát và không được tính là một quy tắc đã khớp.'));
}

export { SignalList };

