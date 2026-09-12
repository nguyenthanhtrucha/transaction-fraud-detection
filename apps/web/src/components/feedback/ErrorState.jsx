// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function ErrorState({
  title = 'Không thể tải dữ liệu',
  description = 'Dữ liệu chưa được thay đổi. Thử tải lại.',
  onRetry,
  retryLabel = 'Tải lại',
  reference,
  size = 'md',
  style
}) {
  const lg = size === 'lg';
  return /*#__PURE__*/React.createElement("div", {
    role: "alert",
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
      background: 'var(--danger-bg)',
      color: 'var(--danger-fg)',
      border: 'var(--border-width) solid var(--danger-bd)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "triangle-alert",
    size: lg ? 22 : 18,
    strokeWidth: 2
  })), /*#__PURE__*/React.createElement("span", {
    style: {
      font: lg ? 'var(--type-h3)' : 'var(--fw-semibold) var(--text-sm)/1.35 var(--font-sans)',
      color: 'var(--text-primary)'
    }
  }, title), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-muted)',
      maxWidth: '46ch',
      textWrap: 'pretty'
    }
  }, description), onRetry ? /*#__PURE__*/React.createElement("button", {
    type: "button",
    onClick: onRetry,
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      marginTop: 'var(--space-3)',
      height: 'var(--control-height)',
      padding: '0 12px',
      font: 'var(--fw-medium) var(--text-sm)/1 var(--font-sans)',
      color: 'var(--text-primary)',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-sm)',
      cursor: 'pointer'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "rotate-cw",
    size: 14
  }), retryLabel) : null, reference ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-mono)',
      color: 'var(--text-faint)'
    }
  }, "M\xE3 tham chi\u1EBFu: ", reference) : null);
}

export { ErrorState };

