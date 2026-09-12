// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';
import { IconButton } from '../forms/IconButton';

const TONES = {
  info: ['var(--info-fg)', 'var(--info-bg)', 'var(--info-bd)', 'info'],
  warning: ['var(--warn-fg)', 'var(--warn-bg)', 'var(--warn-bd)', 'alert-triangle'],
  danger: ['var(--danger-fg)', 'var(--danger-bg)', 'var(--danger-bd)', 'shield-alert'],
  success: ['var(--ok-fg)', 'var(--ok-bg)', 'var(--ok-bd)', 'circle-check']
};
function InlineAlert({
  tone = 'info',
  title,
  children,
  icon,
  actions,
  onDismiss,
  style
}) {
  const [fg, bg, bd, defIcon] = TONES[tone] || TONES.info;
  return /*#__PURE__*/React.createElement("div", {
    role: "status",
    style: {
      display: 'flex',
      alignItems: 'flex-start',
      gap: 'var(--space-5)',
      padding: 'var(--space-5) var(--space-6)',
      background: bg,
      border: 'var(--border-width) solid ' + bd,
      borderRadius: 'var(--radius-panel)',
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      color: fg,
      marginTop: 1,
      flex: '0 0 auto'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: icon || defIcon,
    size: 16,
    strokeWidth: 2
  })), /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1,
      minWidth: 0,
      display: 'flex',
      flexDirection: 'column',
      gap: 4
    }
  }, title ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-semibold) var(--text-sm)/1.35 var(--font-sans)',
      color: fg
    }
  }, title) : null, children ? /*#__PURE__*/React.createElement("div", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-secondary)',
      textWrap: 'pretty'
    }
  }, children) : null, actions ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      gap: 'var(--space-4)',
      marginTop: 6
    }
  }, actions) : null), onDismiss ? /*#__PURE__*/React.createElement(IconButton, {
    icon: "x",
    label: "Bỏ qua",
    size: "sm",
    onClick: onDismiss
  }) : null);
}

export { InlineAlert };

