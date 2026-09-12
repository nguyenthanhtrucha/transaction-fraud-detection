// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function Skeleton({
  variant = 'text',
  width,
  height,
  lines = 3,
  rows = 5,
  columns = 5,
  style
}) {
  if (variant === 'table') {
    return /*#__PURE__*/React.createElement("div", {
      role: "status",
      "aria-busy": "true",
      "aria-label": "\u0110ang t\u1EA3i d\u1EEF li\u1EC7u",
      style: {
        display: 'flex',
        flexDirection: 'column',
        ...style
      }
    }, Array.from({
      length: rows
    }).map((_, r) => /*#__PURE__*/React.createElement("div", {
      key: r,
      style: {
        display: 'grid',
        gridTemplateColumns: 'repeat(' + columns + ',minmax(0,1fr))',
        gap: 'var(--space-6)',
        alignItems: 'center',
        height: 'var(--row-height-compact)',
        padding: '0 12px',
        borderBottom: 'var(--border-width) solid var(--border-subtle)'
      }
    }, Array.from({
      length: columns
    }).map((__, c) => /*#__PURE__*/React.createElement(Bar, {
      key: c,
      w: c === 0 ? '70%' : c === columns - 1 ? '50%' : '85%'
    })))));
  }
  if (variant === 'block') {
    return /*#__PURE__*/React.createElement("div", {
      role: "status",
      "aria-busy": "true",
      style: {
        width: width || '100%',
        height: height || 80,
        borderRadius: 'var(--radius-md)',
        background: 'var(--n-100)',
        ...style
      }
    });
  }
  return /*#__PURE__*/React.createElement("div", {
    role: "status",
    "aria-busy": "true",
    "aria-label": "\u0110ang t\u1EA3i",
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 8,
      ...style
    }
  }, Array.from({
    length: lines
  }).map((_, i) => /*#__PURE__*/React.createElement(Bar, {
    key: i,
    w: i === lines - 1 ? '60%' : '100%'
  })));
}
function Bar({
  w
}) {
  return /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'block',
      width: w,
      height: 10,
      borderRadius: 'var(--radius-xs)',
      background: 'var(--n-100)'
    }
  });
}

export { Skeleton };

