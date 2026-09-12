import React from 'react';
import {
  Panel,
  TrendChart,
  DistributionBar,
  DefinitionList,
  Timeline,
  DataTable,
  Skeleton,
  ErrorState,
} from '../components/index.js';
import { dashPanels } from '../logic/dashPanels.jsx';
import { useAsync } from '../hooks/useAsync.js';
import {
  getDashboardSummary,
  getQueueStatus,
  listAlerts,
  listCases,
  listRules,
} from '../api/endpoints.js';
import { alertRow, caseRow, ruleRow } from '../api/adapters.js';

async function loadDash(kind) {
  const summary = await getDashboardSummary(14);
  const data = { ...summary };
  if (kind === 'analystDash' || kind === 'complianceDash') {
    data.topAlerts = (await listAlerts({ limit: 6 })).map(alertRow);
  }
  if (kind === 'complianceDash') {
    const cases = await listCases({ limit: 200 });
    data.approvals = cases.filter((x) => x.status === 'PENDING_APPROVAL').map(caseRow);
  }
  if (kind === 'health') {
    data.queue = await getQueueStatus().catch(() => null);
  }
  if (kind === 'effectiveness') {
    const rules = (await listRules()).map(ruleRow);
    const byRule = Object.fromEntries((data.effectiveness?.by_rule || []).map((x) => [x.rule_code, x]));
    data.rules = rules.map((r) => ({ ...r, ...(byRule[r.id] || {}) }));
  }
  return data;
}

export default function DashScreen({ cfg, threshold, go, refreshKey }) {
  const { data, error, loading, reload } = useAsync(() => loadDash(cfg.dash), [cfg.dash, refreshKey]);

  if (loading && !data) {
    return <Skeleton variant="card" rows={4} />;
  }
  if (error) {
    return (
      <ErrorState
        title="Không tải được bảng điều khiển"
        description={error.message}
        onRetry={reload}
      />
    );
  }

  const panels = dashPanels(cfg.dash, { threshold, go, data: data || {} });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'stretch' }}>
      {panels.map((p, i) => (
        <div key={i} style={{ flex: p.flex, minWidth: 0, display: 'flex' }}>
          <Panel title={p.title} meta={p.meta} padding={p.padding} style={p.panelStyle}>
            {p.isTrend && (
              <TrendChart values={p.values} labels={p.labels} height={160} unit={p.unit} highlightLast />
            )}
            {p.isDist && <DistributionBar items={p.items} variant="rows" showPercent />}
            {p.isDefs && <DefinitionList items={p.defs} columns={p.defCols} />}
            {p.isTimeline && <Timeline items={p.timeline} />}
            {p.isTable && (
              <DataTable columns={p.columns} rows={p.rows} density="compact" bare onRowClick={p.onRowClick} />
            )}
            {p.isNote && (
              <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-secondary)', textWrap: 'pretty' }}>
                {p.note}
              </p>
            )}
          </Panel>
        </div>
      ))}
      </div>
    </div>
  );
}

