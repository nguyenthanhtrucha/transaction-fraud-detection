// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function Panel({
  title,
  meta,
  actions,
  children,
  footer,
  padding = 'md',
  tone = 'default',
  flush,
  style,
  bodyStyle
}) {
  const pad = {
    none: 0,
    sm: 'var(--space-5)',
    md: 'var(--space-6)',
    lg: 'var(--space-8)'
  }[padding];
  const bd = tone === 'attention' ? 'var(--warn-bd)' : tone === 'critical' ? 'var(--danger-bd)' : 'var(--border-subtle)';
  return /*#__PURE__*/React.createElement("section", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      minWidth: 0,
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid ' + bd,
      borderRadius: 'var(--radius-panel)',
      overflow: 'hidden',
      ...style
    }
  }, title || actions ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      gap: 'var(--space-5)',
      minHeight: 40,
      padding: '0 var(--space-6)',
      borderBottom: flush ? 'none' : 'var(--border-width) solid var(--border-subtle)',
      background: tone === 'attention' ? 'var(--warn-bg)' : tone === 'critical' ? 'var(--danger-bg)' : 'transparent'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      minWidth: 0
    }
  }, /*#__PURE__*/React.createElement("h3", {
    style: {
      font: 'var(--fw-semibold) var(--text-lg)/1.3 var(--font-sans)',
      color: 'var(--text-primary)',
      overflow: 'hidden',
      textOverflow: 'ellipsis',
      whiteSpace: 'nowrap'
    }
  }, title), meta ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.3 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, meta) : null), actions ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-3)',
      flex: '0 0 auto'
    }
  }, actions) : null) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      padding: pad,
      minWidth: 0,
      flex: 1,
      ...bodyStyle
    }
  }, children), footer ? /*#__PURE__*/React.createElement("div", {
    style: {
      padding: '10px var(--space-6)',
      borderTop: 'var(--border-width) solid var(--border-subtle)',
      background: 'var(--n-25)'
    }
  }, footer) : null);
}

export { Panel };

