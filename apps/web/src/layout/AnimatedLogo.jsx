import React from 'react';

// The inline logo lets the signal lines animate on load,
// then a light pulse keeps travelling along each line and the orange node breathes.
// Same geometry as public/images/logo.svg. `inverse` = for dark backgrounds.
// All motion is CSS (index.css, .vg-logo*) and stops under prefers-reduced-motion.
const LINES = ['M7 16H28L38 26H57', 'M7 32H24L35 21L46 32H57', 'M7 48H29L40 37H57'];

export default function AnimatedLogo({ height = 44, inverse = false, animated = true, style }) {
  const line = inverse ? '#B6F24A' : '#0F6B66';
  const pulse = inverse ? '#FFFFFF' : '#9BE22E';
  const text = inverse ? '#FFFFFF' : '#171B21';
  return (
    <svg
      className={animated ? 'vg-logo is-animated' : 'vg-logo'}
      viewBox="0 0 310 72"
      height={height}
      width={(height * 310) / 72}
      role="img"
      aria-label="hệ thống giám sát giao dịch và phát hiện gian lận"
      style={{ display: 'block', overflow: 'visible', ...style }}
    >
      <g transform="translate(8 4)">
        {LINES.map((d, i) => (
          <path
            key={`l${i}`}
            className={`vg-logo__line vg-logo__line--${i + 1}`}
            d={d}
            pathLength="100"
            stroke={line}
            strokeWidth="4.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
          />
        ))}
        {LINES.map((d, i) => (
          <path
            key={`p${i}`}
            className={`vg-logo__pulse vg-logo__pulse--${i + 1}`}
            d={d}
            pathLength="100"
            stroke={pulse}
            strokeWidth="4.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
          />
        ))}
        <circle cx="16" cy="16" r="2.8" fill={line} />
        <circle cx="50" cy="48" r="2.8" fill={line} />
        <circle
          className="vg-logo__dot"
          cx="35"
          cy="21"
          r="6.2"
          fill="#D2570F"
          stroke={inverse ? '#141516' : '#FFFFFF'}
          strokeWidth="2.3"
        />
      </g>
      <text
        className="vg-logo__word"
        x="86"
        y="31"
        fill={text}
        fontFamily="Be Vietnam Pro, IBM Plex Sans, Helvetica, sans-serif"
        fontSize="12.5"
        fontWeight="600"
        letterSpacing="0.7"
      >
        <tspan x="86" dy="0">TRANSACTION MONITORING</tspan>
        <tspan x="86" dy="18">&amp; FRAUD DETECTION</tspan>
      </text>
    </svg>
  );
}
