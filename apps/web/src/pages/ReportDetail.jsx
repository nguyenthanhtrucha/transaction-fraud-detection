import React, { useEffect, useState } from 'react';
import {
  Panel, DefinitionList, Textarea, Input, Button, InlineAlert, Skeleton, ErrorState, StatusBadge, Badge,
} from '../components/index.js';
import { useAsync } from '../hooks/useAsync.js';
import {
  getReport, editReport, reportAction, downloadReportPdf,
} from '../api/endpoints.js';
import { fmtDateTime } from '../logic/format.js';

export default function ReportDetail({ route, roleCode, go, roleKey, currentUser, refreshKey, onRecordCode }) {
  const id = route.id;
  const { data, error, loading, reload } = useAsync(() => getReport(id), [id, refreshKey]);

  useEffect(() => {
    if (data) onRecordCode?.(data.report_code);
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  const [narrative, setNarrative] = useState(null);
  const [returnReason, setReturnReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');

  if (loading && !data) return <Skeleton variant="card" rows={5} />;
  if (error) return <ErrorState title="Không tải được báo cáo" description={error.message} onRetry={reload} />;

  const r = data;
  const text = narrative == null ? r.narrative || '' : narrative;
  const isAnalyst = roleCode === 'ANALYST';
  const isCompliance = roleCode === 'COMPLIANCE_OFFICER';
  const preparedByMe = currentUser && r.prepared_by === currentUser.user_id;
  const editable = isAnalyst && r.status === 'DRAFT' && preparedByMe;

  const run = async (fn, ok) => {
    setBusy(true);
    setErr('');
    try {
      await fn();
      setNarrative(null);
      setReturnReason('');
      await reload();
    } catch (e) {
      setErr(e.message || 'Thao tác thất bại');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 820 }}>
      <Panel title="Báo cáo STR / SAR">
        <DefinitionList
          columns={2}
          items={[
            { label: 'Mã báo cáo', value: r.report_code, mono: true },
            { label: 'Trạng thái', value: <StatusBadge status={r.status} domain="report" size="sm" /> },
            { label: 'Đối tượng', value: r.subject ? `${r.subject} (${r.subject_code})` : '—' },
            { label: 'Vụ việc', value: r.case_code || '—', mono: true },
            { label: 'Người lập', value: r.prepared_by_username || '—', mono: true },
            { label: 'Trình lúc', value: fmtDateTime(r.submitted_at) },
            { label: 'Phê duyệt lúc', value: fmtDateTime(r.approved_at) },
            { label: 'Khóa', value: r.is_locked ? 'Đã khóa' : 'Chưa' },
          ]}
        />
        {r.case_id && (
          <Button size="sm" variant="ghost" icon="folder-open" onClick={() => go(`/app/${roleKey}/cases/${r.case_id}`)} style={{ marginTop: 10 }}>
            Mở vụ việc liên quan
          </Button>
        )}
      </Panel>

      <Panel title="Nội dung">
        {err && <InlineAlert tone="danger" icon="triangle-alert" title={err} />}
        <Textarea
          rows={12}
          value={text}
          onChange={(e) => setNarrative(e.target.value)}
          disabled={!editable || busy}
        />
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center', marginTop: 12 }}>
          {editable && (
            <Button size="sm" variant="primary" icon="save" disabled={busy || text.trim().length < 20}
              onClick={() => run(() => editReport(r.report_id, r.version, text.trim()))}>
              Lưu nháp
            </Button>
          )}
          {isAnalyst && r.status === 'DRAFT' && preparedByMe && (
            <Button size="sm" variant="secondary" icon="send" disabled={busy}
              onClick={() => run(() => reportAction(r.report_id, 'submit', r.version))}>
              Trình báo cáo
            </Button>
          )}
          {isCompliance && r.status === 'SUBMITTED' && !preparedByMe && (
            <>
              <Button size="sm" variant="primary" icon="user-check" disabled={busy}
                onClick={() => run(() => reportAction(r.report_id, 'approve', r.version))}>
                Phê duyệt & khóa
              </Button>
              <Input placeholder="Lý do trả lại" value={returnReason} onChange={(e) => setReturnReason(e.target.value)} style={{ width: 200 }} />
              <Button size="sm" variant="ghost" icon="undo-2" disabled={busy || returnReason.trim().length < 5}
                onClick={() => run(() => reportAction(r.report_id, 'return', r.version, returnReason.trim()))}>
                Trả lại
              </Button>
            </>
          )}
          {r.snapshot && (
            <Button size="sm" variant="ghost" icon="file-down" disabled={busy} onClick={() => downloadReportPdf(r.report_id)}>
              Xuất PDF
            </Button>
          )}
        </div>
      </Panel>
    </div>
  );
}

