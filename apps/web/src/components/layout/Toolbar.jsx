// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function Toolbar({
  children,
  right,
  sticky,
  bordered = true,
  style
}) {
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flexWrap: 'wrap',
      padding: 'var(--space-5) var(--content-gutter)',
      background: 'var(--surface-card)',
      borderBottom: bordered ? 'var(--border-width) solid var(--border-subtle)' : 'none',
      position: sticky ? 'sticky' : 'static',
      top: 0,
      zIndex: 4,
      ...style
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flexWrap: 'wrap',
      minWidth: 0,
      flex: 1
    }
  }, children), right ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flex: '0 0 auto'
    }
  }, right) : null);
}

export { Toolbar };

