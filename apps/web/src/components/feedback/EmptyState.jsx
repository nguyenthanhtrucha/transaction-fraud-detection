// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function EmptyState({
  icon = 'inbox',
  title,
  description,
  action,
  size = 'md',
  style
}) {
  const lg = size === 'lg';
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      gap: 'var(--space-4)',
      padding: lg ? 'var(--space-11) var(--space-8)' : 'var(--space-9) var(--space-8)',
      textAlign: 'center',
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'center',
      width: lg ? 44 : 36,
      height: lg ? 44 : 36,
      borderRadius: 'var(--radius-md)',
      background: 'var(--surface-sunken)',
      color: 'var(--text-faint)',
      marginBottom: 2
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: icon,
    size: lg ? 22 : 18
  })), /*#__PURE__*/React.createElement("span", {
    style: {
      font: lg ? 'var(--type-h3)' : 'var(--fw-semibold) var(--text-sm)/1.35 var(--font-sans)',
      color: 'var(--text-primary)'
    }
  }, title), description ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-muted)',
      maxWidth: '46ch',
      textWrap: 'pretty'
    }
  }, description) : null, action ? /*#__PURE__*/React.createElement("span", {
    style: {
      marginTop: 'var(--space-3)'
    }
  }, action) : null);
}

export { EmptyState };

