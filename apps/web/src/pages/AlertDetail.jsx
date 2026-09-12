import React, { useEffect } from 'react';
import {
  Panel,
  RiskScore,
  RuleMatchCard,
  SignalList,
  DefinitionList,
  Timeline,
  Skeleton,
  ErrorState,
  Badge,
} from '../components/index.js';
import { alertDetailData } from '../logic/detailData.jsx';
import { useAsync } from '../hooks/useAsync.js';
import { getAlert } from '../api/endpoints.js';

export default function AlertDetail({ route, roleKey, go, refreshKey, alertEvent, onAlertLoaded }) {
  const { data, error, loading, reload } = useAsync(
    () => getAlert(route.id),
    [route.id, refreshKey],
  );

  // Hand the loaded state to the shell so the header offers only valid actions.
  useEffect(() => {
    if (data) onAlertLoaded?.(data);
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  // Another user acting on this alert (claim, dismiss, open case) → refresh.
  useEffect(() => {
    if (alertEvent?.type === 'alert.updated' && alertEvent.alert_id === route.id) reload();
  }, [alertEvent]); // eslint-disable-line react-hooks/exhaustive-deps

  if (loading && !data) return <Skeleton variant="card" rows={5} />;
  if (error) {
    return <ErrorState title="Không tải được cảnh báo" description={error.message} onRetry={reload} />;
  }
  const d = alertDetailData({ data, roleKey, go });
  if (!d) return null;

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'flex-start' }}>
      <div style={{ flex: '2 1 460px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
        <Panel
          title="Điểm rủi ro"
          meta={d.scoreMeta}
          actions={
            d.caseCode ? (
              <Badge tone="neutral" size="sm" mono>
                {d.caseCode}
              </Badge>
            ) : null
          }
        >
          <RiskScore score={d.score} level={d.level} variant="large" />
        </Panel>

        <Panel title="Quy tắc giám sát đã khớp" meta={d.ruleMeta}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {d.rules.length === 0 && (
              <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>
                Không có bản ghi quy tắc khớp cho cảnh báo này.
              </p>
            )}
            {d.rules.map((rule) => (
              <RuleMatchCard key={rule.ruleId} {...rule} />
            ))}
          </div>
        </Panel>

        <Panel title="Tín hiệu bối cảnh" meta="Không tính vào điểm rủi ro">
          <SignalList items={d.signals} columns={2} note={false} />
        </Panel>
      </div>

      <div style={{ flex: '1 1 300px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
        <Panel title="Giao dịch kích hoạt cảnh báo" actions={d.txnAction}>
          <DefinitionList items={d.txnDefs} columns={1} />
        </Panel>
        <Panel title="Khách hàng">
          <DefinitionList items={d.customerDefs} columns={1} />
        </Panel>
        <Panel title="Hoạt động" meta="Mới nhất trước">
          {d.timeline.length ? (
            <Timeline items={d.timeline} />
          ) : (
            <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>
              Chưa có hoạt động nào được ghi.
            </p>
          )}
        </Panel>
      </div>
    </div>
  );
}

