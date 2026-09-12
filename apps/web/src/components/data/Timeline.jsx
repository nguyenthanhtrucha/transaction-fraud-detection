// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

const TONES = {
  neutral: 'var(--n-400)',
  accent: 'var(--accent)',
  success: 'var(--ok-solid)',
  warning: 'var(--warn-solid)',
  danger: 'var(--danger-solid)',
  purple: 'var(--purple-solid)'
};
function Timeline({
  items = [],
  style
}) {
  return /*#__PURE__*/React.createElement("ol", {
    style: {
      listStyle: 'none',
      margin: 0,
      padding: 0,
      display: 'flex',
      flexDirection: 'column',
      ...style
    }
  }, items.map((it, i) => {
    const color = TONES[it.tone || 'neutral'];
    const last = i === items.length - 1;
    return /*#__PURE__*/React.createElement("li", {
      key: i,
      style: {
        display: 'grid',
        gridTemplateColumns: '24px minmax(0,1fr)',
        columnGap: 'var(--space-5)'
      }
    }, /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center'
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: 22,
        height: 22,
        borderRadius: '50%',
        background: 'var(--surface-card)',
        border: 'var(--border-width-strong) solid ' + color,
        color
      }
    }, /*#__PURE__*/React.createElement(Icon, {
      name: it.icon || 'circle',
      size: 12,
      strokeWidth: 2
    })), !last ? /*#__PURE__*/React.createElement("span", {
      style: {
        flex: 1,
        width: 1,
        background: 'var(--border-default)',
        minHeight: 16
      }
    }) : null), /*#__PURE__*/React.createElement("div", {
      style: {
        paddingBottom: last ? 0 : 'var(--space-6)',
        minWidth: 0
      }
    }, /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        alignItems: 'baseline',
        gap: 'var(--space-4)',
        flexWrap: 'wrap'
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-medium) var(--text-sm)/1.35 var(--font-sans)',
        color: 'var(--text-primary)'
      }
    }, it.title), /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-regular) var(--text-xs)/1.3 var(--font-mono)',
        color: 'var(--text-faint)',
        fontVariantNumeric: 'tabular-nums'
      }
    }, it.timestamp)), it.actor ? /*#__PURE__*/React.createElement("div", {
      style: {
        font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
        color: 'var(--text-muted)',
        marginTop: 2
      }
    }, it.actor, it.role ? ' · ' + it.role : '') : null, it.body ? /*#__PURE__*/React.createElement("div", {
      style: {
        font: 'var(--type-body-sm)',
        color: 'var(--text-secondary)',
        marginTop: 6,
        textWrap: 'pretty'
      }
    }, it.body) : null, it.meta ? /*#__PURE__*/React.createElement("div", {
      style: {
        marginTop: 6,
        display: 'flex',
        gap: 6,
        flexWrap: 'wrap'
      }
    }, it.meta) : null));
  }));
}

export { Timeline };

