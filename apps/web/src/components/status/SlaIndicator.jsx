// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function SlaIndicator({
  hoursRemaining = 0,
  breached,
  target,
  compact,
  style
}) {
  const over = breached || hoursRemaining < 0;
  const warn = !over && hoursRemaining <= 4;
  const fg = over ? 'var(--danger-fg)' : warn ? 'var(--warn-fg)' : 'var(--text-secondary)';
  const abs = Math.abs(hoursRemaining);
  const txt = abs >= 24 ? (abs / 24).toFixed(abs % 24 ? 1 : 0) + 'd' : abs + 'h';
  return /*#__PURE__*/React.createElement("span", {
    title: target ? 'Hạn xử lý ' + target : undefined,
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 5,
      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-sans)',
      color: fg,
      ...style
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: over ? 'clock-alert' : 'clock',
    size: 13
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      fontFamily: 'var(--font-mono)',
      fontVariantNumeric: 'tabular-nums'
    }
  }, txt), compact ? null : /*#__PURE__*/React.createElement("span", {
    style: {
      color: over ? fg : 'var(--text-muted)',
      fontWeight: 400
    }
  }, over ? 'quá hạn' : 'còn lại'));
}

export { SlaIndicator };

