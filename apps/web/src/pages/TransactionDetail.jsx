import React, { useEffect } from 'react';
import {
  Panel,
  RiskScore,
  RuleMatchCard,
  DefinitionList,
  DataTable,
  Timeline,
  Skeleton,
  ErrorState,
  InlineAlert,
} from '../components/index.js';
import { txnDetailData } from '../logic/detailData.jsx';
import { useAsync } from '../hooks/useAsync.js';
import { getTransaction } from '../api/endpoints.js';

export default function TransactionDetail({ route, roleKey, go, refreshKey, onRecordCode }) {
  const { data, error, loading, reload } = useAsync(
    () => getTransaction(route.id),
    [route.id, refreshKey],
  );

  useEffect(() => {
    if (data) onRecordCode?.(data.transaction_ref);
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  if (loading && !data) return <Skeleton variant="card" rows={5} />;
  if (error) {
    return <ErrorState title="Không tải được giao dịch" description={error.message} onRetry={reload} />;
  }
  const d = txnDetailData({ data, roleKey, go });
  if (!d) return null;

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'flex-start' }}>
      <div style={{ flex: '2 1 460px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
        <Panel title="Bản ghi giao dịch" meta={d.txnMeta}>
          <DefinitionList items={d.txnDefs} columns={2} />
        </Panel>

        <Panel title="Kết quả đánh giá quy tắc" meta={d.score == null ? undefined : d.ruleMeta}>
          {d.score == null ? (
            <InlineAlert tone="info" icon="clock">
              Giao dịch chưa được đánh giá quy tắc.
            </InlineAlert>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              <RiskScore score={d.score} level={d.level} variant="large" />
              {d.rules.map((rule) => (
                <RuleMatchCard key={rule.ruleId} {...rule} />
              ))}
            </div>
          )}
        </Panel>

        <Panel title="Giao dịch cùng tài khoản" meta="Cửa sổ 48 giờ" padding="none">
          <DataTable
            columns={d.relatedColumns}
            rows={d.relatedRows}
            density="compact"
            bare
            onRowClick={d.onRelatedClick}
          />
        </Panel>
      </div>

      <div style={{ flex: '1 1 300px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
        <Panel title="Khách hàng & tài khoản">
          <DefinitionList items={d.customerDefs} columns={1} />
        </Panel>
        <Panel title="Cảnh báo liên quan" padding="none">
          <DataTable
            columns={d.alertColumns}
            rows={d.alertRows}
            density="compact"
            bare
            onRowClick={d.onAlertClick}
          />
        </Panel>
        <Panel title="Hoạt động">
          <Timeline items={d.timeline} />
        </Panel>
      </div>
    </div>
  );
}

