// Shared DataTable column helpers + cell renderers, ported from the design canvas
// DCLogic (`col`, and the `risk`/`score`/`status`/`sla` closures in `listConfig`).
import React from 'react';
import { RiskBadge, StatusBadge, SlaIndicator, VersionBadge, RoleBadge, riskLevelOf } from '../components/index.js';

export function col(key, header, opts) {
  return { key, header, ...(opts || {}) };
}

// Risk-level foreground colours (the configured risk-level bands, not the alert
// threshold). Used to tint the bare score number in list tables.
const SCORE_FG = {
  low: 'var(--risk-low-fg)',
  medium: 'var(--risk-med-fg)',
  high: 'var(--risk-high-fg)',
  critical: 'var(--risk-crit-fg)',
};

function ScoreCell({ score }) {
  const n = score == null || score === '' ? NaN : Number(score);
  const text = Number.isFinite(n) ? (Number.isInteger(n) ? String(n) : n.toFixed(2)) : '—';
  return (
    <span
      style={{
        font: 'var(--fw-semibold) var(--text-sm)/1 var(--font-mono)',
        fontVariantNumeric: 'tabular-nums',
        color: SCORE_FG[riskLevelOf(n)] || 'var(--text-primary)',
      }}
    >
      {text}
    </span>
  );
}

// `threshold` is kept for signature compatibility; list tables now show the score
// as a plain tinted number with no track or threshold marker.
export function cells(threshold) { // eslint-disable-line no-unused-vars
  return {
    risk: (level) => <RiskBadge level={level} size="sm" variant="dot" />,
    score: (score) => <ScoreCell score={score} />,
    status: (status, domain) => <StatusBadge status={status} domain={domain} size="sm" />,
    sla: (hoursRemaining, target = '24h phân loại') => (
      <SlaIndicator hoursRemaining={hoursRemaining} target={target} compact />
    ),
    version: (version) => <VersionBadge version={version} size="sm" />,
    role: (role) => <RoleBadge role={role} size="sm" />,
  };
}

