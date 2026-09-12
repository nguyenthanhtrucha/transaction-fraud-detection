// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';
import { IconButton } from '../forms/IconButton';

const TONES = {
  info: ['var(--info-fg)', 'var(--info-bg)', 'var(--info-bd)', 'info'],
  success: ['var(--ok-fg)', 'var(--ok-bg)', 'var(--ok-bd)', 'circle-check'],
  warning: ['var(--warn-fg)', 'var(--warn-bg)', 'var(--warn-bd)', 'triangle-alert'],
  danger: ['var(--danger-fg)', 'var(--danger-bg)', 'var(--danger-bd)', 'shield-alert']
};
function Toast({
  tone = 'info',
  title,
  children,
  icon,
  action,
  onDismiss,
  persistent,
  count,
  style
}) {
  const t = TONES[tone] || TONES.info;
  return /*#__PURE__*/React.createElement("div", {
    role: "status",
    "aria-live": "polite",
    style: {
      display: 'flex',
      alignItems: 'flex-start',
      gap: 'var(--space-5)',
      minWidth: 300,
      maxWidth: 420,
      padding: 'var(--space-5) var(--space-6)',
      background: 'var(--surface-raised)',
      border: 'var(--border-width) solid ' + t[2],
      borderLeft: '3px solid ' + t[0],
      borderRadius: 'var(--radius-panel)',
      boxShadow: 'var(--shadow-2)',
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      color: t[0],
      marginTop: 1,
      flex: '0 0 auto'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: icon || t[3],
    size: 16,
    strokeWidth: 2
  })), /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1,
      minWidth: 0,
      display: 'flex',
      flexDirection: 'column',
      gap: 3
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      font: 'var(--fw-semibold) var(--text-sm)/1.35 var(--font-sans)',
      color: 'var(--text-primary)'
    }
  }, title, count != null ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-mono)',
      padding: '2px 5px',
      borderRadius: 'var(--radius-sm)',
      background: t[1],
      color: t[0]
    }
  }, count) : null), children ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-secondary)',
      textWrap: 'pretty'
    }
  }, children) : null, action ? /*#__PURE__*/React.createElement("span", {
    style: {
      marginTop: 6
    }
  }, action) : null), onDismiss && !persistent ? /*#__PURE__*/React.createElement(IconButton, {
    icon: "x",
    label: "\u0110\xF3ng",
    size: "sm",
    onClick: onDismiss
  }) : null);
}
function ToastStack({
  children,
  position = 'bottom-right',
  style
}) {
  const pos = position === 'top-right' ? {
    top: 'var(--space-6)',
    right: 'var(--space-6)'
  } : {
    bottom: 'var(--space-6)',
    right: 'var(--space-6)'
  };
  return /*#__PURE__*/React.createElement("div", {
    style: {
      position: 'fixed',
      zIndex: 60,
      display: 'flex',
      flexDirection: 'column',
      gap: 'var(--space-4)',
      ...pos,
      ...style
    }
  }, children);
}

export { Toast, ToastStack };

