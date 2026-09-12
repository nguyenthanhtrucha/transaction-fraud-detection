// code, name and its weight. Expanded: what the pattern means in business terms,
// what to check next, the observed facts in plain language, and evidence links.
import React from 'react';
import { Icon } from '../core/Icon';
import { Badge } from '../status/Badge';

const ACCENT = {
  neutral: 'var(--n-400)',
  low: 'var(--risk-low-solid)',
  medium: 'var(--risk-med-solid)',
  high: 'var(--risk-high-solid)',
  critical: 'var(--risk-crit-solid)'
};
const GROUP_TONE = {
  TM: 'accent',
  FRD: 'purple'
};

function RuleMatchCard({
  ruleId,
  name,
  group,
  version,
  contribution,
  contributionLabel,
  weight,
  observed,
  check,
  parameters = [],
  signals = [],
  evidence = [],
  defaultOpen = false,
  tone = 'neutral',
  onOpenVersion,
  onOpenEvidence,
  style
}) {
  const [open, setOpen] = React.useState(defaultOpen);
  const groupCode = group || String(ruleId || '').split('-')[0];
  return (
    <div
      style={{
        border: 'var(--border-width) solid var(--border-subtle)',
        borderRadius: 'var(--radius-lg)',
        background: 'var(--surface-card)',
        overflow: 'hidden',
        ...style
      }}
    >
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        style={{
          display: 'grid',
          gridTemplateColumns: 'minmax(0,1fr) auto auto',
          alignItems: 'center',
          gap: 'var(--space-5)',
          width: '100%',
          padding: '12px 14px',
          background: 'transparent',
          border: 'none',
          cursor: 'pointer',
          textAlign: 'left'
        }}
      >
        <span style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)', minWidth: 0, flexWrap: 'wrap' }}>
          <span style={{ width: 3, height: 22, borderRadius: 2, background: ACCENT[tone] || ACCENT.neutral, flex: '0 0 auto' }} />
          <Badge mono size="sm" tone={GROUP_TONE[groupCode] || 'neutral'}>{ruleId}</Badge>
          <span style={{ font: 'var(--fw-medium) var(--text-md)/1.35 var(--font-sans)', color: 'var(--text-primary)' }}>
            {name}
          </span>
        </span>
        <span
          title="Trọng số của quy tắc: mức độ tin cậy của dấu hiệu khi kết hợp thành điểm rủi ro"
          style={{ display: 'flex', alignItems: 'baseline', gap: 5, flex: '0 0 auto' }}
        >
          {contributionLabel != null ? (
            <>
              <span style={{ font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)', color: 'var(--text-faint)' }}>trọng số</span>
              <span style={{ font: 'var(--fw-semibold) var(--text-sm)/1 var(--font-mono)', fontVariantNumeric: 'tabular-nums', color: 'var(--text-primary)' }}>
                {contributionLabel}
              </span>
            </>
          ) : (
            <span style={{ font: 'var(--fw-semibold) var(--text-sm)/1 var(--font-mono)', fontVariantNumeric: 'tabular-nums', color: 'var(--text-primary)' }}>
              +{contribution}
            </span>
          )}
          {weight != null ? (
            <span style={{ font: 'var(--fw-regular) var(--text-2xs)/1 var(--font-mono)', color: 'var(--text-faint)' }}>trọng số {weight}</span>
          ) : null}
        </span>
        <Icon name={open ? 'chevron-up' : 'chevron-down'} size={14} color="var(--text-faint)" />
      </button>

      {open ? (
        <div style={{ padding: '0 16px 14px 29px', display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {observed ? (
            <Section label="Ý nghĩa">
              <p style={{ margin: 0, font: 'var(--type-body)', color: 'var(--text-secondary)', textWrap: 'pretty' }}>{observed}</p>
            </Section>
          ) : null}

          {parameters.length ? (
            <Section label={'Tham số đã khớp' + (version ? ' · ' + String(version) : '')}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(150px,1fr))', gap: 6 }}>
                {parameters.map((p, i) => (
                  <div key={i} style={rowStyle}>
                    <span style={{ font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-mono)', color: 'var(--text-muted)' }}>{p.key}</span>
                    <span style={{ font: 'var(--fw-medium) var(--text-xs)/1.4 var(--font-mono)', color: 'var(--text-primary)' }}>{p.value}</span>
                  </div>
                ))}
              </div>
              {onOpenVersion ? (
                <button type="button" onClick={onOpenVersion} style={linkBtn}>
                  Xem cấu hình đầy đủ của {String(version || '')}
                </button>
              ) : null}
            </Section>
          ) : null}

          {signals.length ? (
            <Section label="Dấu hiệu ghi nhận">
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {signals.map((s, i) => (
                  <div key={i} style={rowStyle}>
                    <span style={{ font: 'var(--fw-regular) var(--text-sm)/1.4 var(--font-sans)', color: 'var(--text-secondary)' }}>{s.label}</span>
                    <span style={{ font: 'var(--fw-medium) var(--text-sm)/1.4 var(--font-sans)', fontVariantNumeric: 'tabular-nums', color: 'var(--text-primary)', textAlign: 'right', overflowWrap: 'anywhere' }}>
                      {s.value}
                    </span>
                  </div>
                ))}
              </div>
            </Section>
          ) : null}

          {check ? (
            <Section label="Gợi ý kiểm tra">
              <p style={{ margin: 0, font: 'var(--type-body)', color: 'var(--text-secondary)', textWrap: 'pretty' }}>{check}</p>
            </Section>
          ) : null}

          {evidence.length ? (
            <Section label="Bằng chứng">
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {evidence.map((e, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => onOpenEvidence && onOpenEvidence(e)}
                    style={{
                      display: 'inline-flex', alignItems: 'center', gap: 5, height: 26, padding: '0 10px',
                      borderRadius: 'var(--radius-pill)', background: 'var(--accent-subtle)',
                      border: 'var(--border-width) solid var(--accent-border)', color: 'var(--brand-fg)',
                      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-sans)', cursor: 'pointer'
                    }}
                  >
                    <Icon name="link" size={11} />
                    {e.label || e.id}
                  </button>
                ))}
              </div>
            </Section>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function Section({ label, children }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      {/* Section heading: dark, bold, uppercase — gives the card a clear structure. */}
      <span style={{ font: '700 13px/1.2 var(--font-sans)', letterSpacing: '.06em', textTransform: 'uppercase', color: 'var(--text-primary)' }}>
        {label}
      </span>
      {children}
    </div>
  );
}

// Label on the left, value on the right; long values wrap instead of overlapping.
const rowStyle = {
  display: 'grid',
  gridTemplateColumns: 'minmax(0,1fr) minmax(0,1.2fr)',
  alignItems: 'baseline',
  gap: 'var(--space-5)',
  padding: '7px 10px',
  background: 'var(--n-25)',
  border: 'var(--border-width) solid var(--border-subtle)',
  borderRadius: 'var(--radius-md)'
};
const linkBtn = {
  alignSelf: 'flex-start',
  border: 'none',
  background: 'transparent',
  padding: 0,
  cursor: 'pointer',
  font: 'var(--fw-medium) var(--text-xs)/1.4 var(--font-sans)',
  color: 'var(--text-link)'
};

export { RuleMatchCard };

