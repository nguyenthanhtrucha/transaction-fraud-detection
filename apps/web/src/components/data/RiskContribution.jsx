// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

const SOLID = {
  low: 'var(--risk-low-solid)',
  medium: 'var(--risk-med-solid)',
  high: 'var(--risk-high-solid)',
  critical: 'var(--risk-crit-solid)',
  neutral: 'var(--n-400)'
};
function RiskContribution({
  items = [],
  total,
  max,
  showBar = true,
  style
}) {
  const sum = total != null ? total : items.reduce((s, i) => s + (i.contribution || 0), 0);
  const scale = max || sum || 1;
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 8,
      ...style
    }
  }, showBar ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      height: 8,
      borderRadius: 'var(--radius-pill)',
      overflow: 'hidden',
      background: 'var(--n-150)'
    }
  }, items.map((it, i) => /*#__PURE__*/React.createElement("span", {
    key: it.ruleId || i,
    title: (it.ruleId || '') + ' +' + it.contribution,
    style: {
      width: it.contribution / scale * 100 + '%',
      background: SOLID[it.tone || 'neutral']
    }
  }))) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 4
    }
  }, items.map((it, i) => /*#__PURE__*/React.createElement("div", {
    key: it.ruleId || i,
    style: {
      display: 'grid',
      gridTemplateColumns: '10px minmax(0,1fr) 52px',
      alignItems: 'center',
      gap: 8
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      width: 8,
      height: 8,
      borderRadius: 2,
      background: SOLID[it.tone || 'neutral']
    }
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-secondary)',
      overflow: 'hidden',
      textOverflow: 'ellipsis',
      whiteSpace: 'nowrap'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      fontFamily: 'var(--font-mono)',
      color: 'var(--text-primary)'
    }
  }, it.ruleId), it.name ? ' · ' + it.name : ''), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-semibold) var(--text-xs)/1.4 var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)',
      textAlign: 'right'
    }
  }, "+", it.contribution))), /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'grid',
      gridTemplateColumns: '10px minmax(0,1fr) 52px',
      gap: 8,
      paddingTop: 6,
      borderTop: 'var(--border-width) solid var(--border-subtle)'
    }
  }, /*#__PURE__*/React.createElement("span", null), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-secondary)'
    }
  }, "T\u1ED5ng \u0111i\u1EC3m r\u1EE7i ro"), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-semibold) var(--text-sm)/1.4 var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)',
      textAlign: 'right'
    }
  }, sum))));
}

export { RiskContribution };

