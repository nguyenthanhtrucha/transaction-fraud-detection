// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { RiskBadge } from '../status/RiskBadge';

const SOLID = {
  low: 'var(--risk-low-solid)',
  medium: 'var(--risk-med-solid)',
  high: 'var(--risk-high-solid)',
  critical: 'var(--risk-crit-solid)'
};
function DistributionBar({
  items = [],
  variant = 'rows',
  showPercent = true,
  style
}) {
  const total = items.reduce((s, i) => s + (i.count || 0), 0) || 1;
  if (variant === 'stacked') {
    return /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        flexDirection: 'column',
        gap: 8,
        ...style
      }
    }, /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        height: 10,
        borderRadius: 'var(--radius-pill)',
        overflow: 'hidden',
        background: 'var(--n-150)'
      }
    }, items.map(it => /*#__PURE__*/React.createElement("span", {
      key: it.level,
      title: it.label + ' · ' + it.count,
      style: {
        width: it.count / total * 100 + '%',
        background: SOLID[it.level]
      }
    }))), /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        gap: 14,
        flexWrap: 'wrap'
      }
    }, items.map(it => /*#__PURE__*/React.createElement("span", {
      key: it.level,
      style: {
        display: 'inline-flex',
        alignItems: 'center',
        gap: 6,
        font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)',
        color: 'var(--text-secondary)'
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        width: 8,
        height: 8,
        borderRadius: 2,
        background: SOLID[it.level]
      }
    }), it.label, /*#__PURE__*/React.createElement("span", {
      style: {
        fontFamily: 'var(--font-mono)',
        fontVariantNumeric: 'tabular-nums',
        color: 'var(--text-primary)'
      }
    }, it.count)))));
  }
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 10,
      ...style
    }
  }, items.map(it => {
    const pct = Math.round(it.count / total * 100);
    return /*#__PURE__*/React.createElement("div", {
      key: it.level,
      style: {
        display: 'grid',
        // cột nhãn rộng hơn để RiskBadge tiếng Việt ("Nghiêm trọng", "Trung bình") không bị tràn
        gridTemplateColumns: '124px minmax(0,1fr) 44px' + (showPercent ? ' 40px' : ''),
        alignItems: 'center',
        gap: 'var(--space-5)'
      }
    }, /*#__PURE__*/React.createElement(RiskBadge, {
      level: it.level,
      size: "sm"
    }), /*#__PURE__*/React.createElement("span", {
      style: {
        display: 'block',
        height: 6,
        borderRadius: 'var(--radius-pill)',
        background: 'var(--n-150)',
        overflow: 'hidden'
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        display: 'block',
        width: pct + '%',
        height: '100%',
        background: SOLID[it.level]
      }
    })), /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--type-numeric)',
        fontVariantNumeric: 'tabular-nums',
        textAlign: 'right',
        color: 'var(--text-primary)'
      }
    }, it.count), showPercent ? /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-regular) var(--text-xs)/1 var(--font-mono)',
        textAlign: 'right',
        color: 'var(--text-muted)'
      }
    }, pct, "%") : null);
  }));
}

export { DistributionBar };

