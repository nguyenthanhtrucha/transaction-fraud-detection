// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

// Ranh giới mức rủi ro do Admin cấu hình (system_config.risk_levels); SystemConfigProvider
// gọi setRiskBands khi tải cấu hình. 25/50/80 chỉ là giá trị trước khi tải xong.
let BANDS = { medium: 25, high: 50, critical: 80 };
function setRiskBands(levels) {
  const m = Number(levels?.medium), h = Number(levels?.high), c = Number(levels?.critical);
  if ([m, h, c].every(Number.isFinite) && m < h && h < c) BANDS = { medium: m, high: h, critical: c };
}
function riskLevelOf(score) {
  if (score >= BANDS.critical) return 'critical';
  if (score >= BANDS.high) return 'high';
  if (score >= BANDS.medium) return 'medium';
  return 'low';
}
const LEVEL_LABEL = {
  low: 'THẤP',
  medium: 'TRUNG BÌNH',
  high: 'CAO',
  critical: 'NGHIÊM TRỌNG'
};
const SOLID = {
  low: 'var(--risk-low-solid)',
  medium: 'var(--risk-med-solid)',
  high: 'var(--risk-high-solid)',
  critical: 'var(--risk-crit-solid)'
};
const FG = {
  low: 'var(--risk-low-fg)',
  medium: 'var(--risk-med-fg)',
  high: 'var(--risk-high-fg)',
  critical: 'var(--risk-crit-fg)'
};
function RiskScore({
  score = 0,
  max = 100,
  level,
  threshold,
  matchedRules,
  variant = 'bar',
  width = 120,
  label,
  style
}) {
  const lv = level || riskLevelOf(score);
  const pct = Math.max(0, Math.min(100, score / max * 100));
  const color = SOLID[lv];
  if (variant === 'number') {
    return /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-semibold) var(--text-md)/1 var(--font-mono)',
        fontVariantNumeric: 'tabular-nums',
        color: 'var(--text-primary)',
        ...style
      }
    }, score, /*#__PURE__*/React.createElement("span", {
      style: {
        color: 'var(--text-faint)',
        fontWeight: 400
      }
    }, "/", max));
  }
  if (variant === 'large') {
    return /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        flexDirection: 'column',
        gap: 10,
        ...style
      }
    }, /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        alignItems: 'baseline',
        gap: 8,
        flexWrap: 'wrap'
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-semibold) var(--text-5xl)/.9 var(--font-mono)',
        fontVariantNumeric: 'tabular-nums',
        color: FG[lv],
        letterSpacing: 'var(--track-display)'
      }
    }, score), /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-regular) var(--text-lg)/1 var(--font-mono)',
        color: 'var(--text-faint)'
      }
    }, "/", max), /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-semibold) var(--text-sm)/1 var(--font-sans)',
        letterSpacing: '.04em',
        color: FG[lv]
      }
    }, LEVEL_LABEL[lv])), /*#__PURE__*/React.createElement(Track, {
      pct: pct,
      color: color,
      threshold: threshold,
      max: max,
      width: "100%",
      height: 8
    }), /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        flexDirection: 'column',
        gap: 3
      }
    }, matchedRules != null ?/*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
        color: 'var(--text-secondary)'
      }
    }, matchedRules, " quy t\u1EAFc gi\xE1m s\xE1t \u0111\xE3 kh\u1EDBp") : null, label ? /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--fw-regular) var(--text-xs)/1.5 var(--font-sans)',
        color: 'var(--text-muted)',
        textWrap: 'pretty'
      }
    }, label) : null));
  }
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 8,
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-semibold) var(--text-sm)/1 var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)',
      minWidth: 22,
      textAlign: 'right'
    }
  }, score), /*#__PURE__*/React.createElement(Track, {
    pct: pct,
    color: color,
    threshold: threshold,
    max: max,
    width: width,
    height: 5
  }));
}

// Thanh điểm thuần: không vẽ vạch ngưỡng trên track (ngưỡng được nêu bằng chữ
// trong phần giải thích điểm, không làm rối thanh).
function Track({
  pct,
  color,
  width,
  height
}) {
  return /*#__PURE__*/React.createElement("span", {
    style: {
      position: 'relative',
      display: 'block',
      width,
      height,
      borderRadius: 'var(--radius-pill)',
      background: 'var(--n-150)'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      position: 'absolute',
      inset: 0,
      width: pct + '%',
      background: color,
      borderRadius: 'var(--radius-pill)'
    }
  }));
}

export { riskLevelOf, setRiskBands, RiskScore };

