import React, { useEffect, useRef, useState } from 'react';
import {
  Tabs,
  Panel,
  DefinitionList,
  DataTable,
  Timeline,
  Textarea,
  Button,
  Select,
  Input,
  InlineAlert,
  StatusBadge,
  RiskBadge,
  SlaIndicator,
  Skeleton,
  ErrorState,
} from '../components/index.js';
import { useAsync } from '../hooks/useAsync.js';
import {
  getCase,
  listCaseEvidence,
  listReports,
  listAuditLogs,
  transitionCase,
  createReport,
  editReport,
  reportAction,
  downloadReportPdf,
  uploadCaseEvidence,
  downloadEvidence,
} from '../api/endpoints.js';
import { fmtDateTime, fmtMoney, fmtSize, riskKey } from '../logic/format.js';
import { auditActionLabel, CUSTOMER_RISK_LABEL, CUSTOMER_TYPE_LABEL, txTypeLabel } from '../api/adapters.js';
import { casePermissions } from '../logic/casePermissions.js';

const CONCLUSIONS = [
  { value: '', label: '— Chọn kết luận —' },
  { value: 'CONFIRMED_FRAUD', label: 'Xác nhận gian lận' },
  { value: 'CONFIRMED_AML', label: 'Xác nhận rửa tiền' },
  { value: 'FALSE_POSITIVE', label: 'Cảnh báo sai' },
  { value: 'INCONCLUSIVE', label: 'Chưa kết luận được' },
];
const conclusionLabel = (code) => CONCLUSIONS.find((c) => c.value === code)?.label || code || 'Chưa kết luận';

const REPORT_STATUS = { DRAFT: 'Bản nháp', SUBMITTED: 'Chờ phê duyệt', APPROVED: 'Đã phê duyệt' };
const reportStatusLabel = (code) => REPORT_STATUS[code] || code;

async function loadCaseBundle(id) {
  const [kase, evidence, reports, audit] = await Promise.all([
    getCase(id),
    listCaseEvidence(id).catch(() => []),
    listReports(id).catch(() => []),
    listAuditLogs({ targetTable: 'cases', targetId: id, limit: 100 }).catch(() => []),
  ]);
  return { kase, evidence, reports, audit };
}

export default function CaseWorkspace({
  route, roleCode, go, roleKey, isAdminReadOnly, toast, refreshKey, reloadShell, currentUser, caseEvent, onRecordCode,
}) {
  const id = route.id;
  const { data, error, loading, reload } = useAsync(() => loadCaseBundle(id), [id, refreshKey]);

  useEffect(() => {
    if (data?.kase) onRecordCode?.(data.kase.case_code);
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  // Case / report events for this case (another user approving, returning a
  // report, …) refresh the workspace; draft text in the editor is kept.
  useEffect(() => {
    if (caseEvent?.case_id === id) reload();
  }, [caseEvent]); // eslint-disable-line react-hooks/exhaustive-deps

  const [tab, setTab] = useState('overview');
  const [conclusion, setConclusion] = useState('');
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState('');
  const fileInput = useRef(null);

  // report editor state
  const [selectedReportId, setSelectedReportId] = useState(null);
  const [narrative, setNarrative] = useState('');
  const [returnReason, setReturnReason] = useState('');

  if (loading && !data) return <Skeleton variant="card" rows={6} />;
  if (error) return <ErrorState title="Không tải được vụ việc" description={error.message} onRetry={reload} />;

  const { kase, evidence, reports, audit } = data;
  // Investigation (start, conclude, submit) is Analyst work; Compliance Officer
  // only reviews and approves a conclusion that is pending approval.
  const isAnalyst = !isAdminReadOnly && roleCode === 'ANALYST';
  const isCompliance = !isAdminReadOnly && roleCode === 'COMPLIANCE_OFFICER';
  const perms = casePermissions(kase, reports, {
    roleCode, userId: currentUser?.user_id, readOnly: isAdminReadOnly,
  });
  const isOpener = perms.isOpener;

  const run = async (fn, okMsg) => {
    setBusy(true);
    setActionError('');
    try {
      await fn();
      if (okMsg) toast?.({ title: okMsg });
      await reload();
      reloadShell?.();
    } catch (e) {
      setActionError(e.message || 'Thao tác thất bại');
    } finally {
      setBusy(false);
    }
  };

  const selectedReport = reports.find((r) => r.report_id === selectedReportId) || null;

  const chooseReport = (r) => {
    setSelectedReportId(r ? r.report_id : 'new');
    setNarrative(r ? r.narrative || '' : '');
    setReturnReason('');
    setActionError('');
  };

  const saveReport = () =>
    run(async () => {
      if (selectedReportId === 'new' || !selectedReport) {
        const created = await createReport(kase.case_id, narrative.trim());
        setSelectedReportId(created.report_id);
      } else {
        const updated = await editReport(selectedReport.report_id, selectedReport.version, narrative.trim());
        setSelectedReportId(updated.report_id);
      }
    }, 'Đã lưu báo cáo');

  const doReportAction = (action) =>
    run(
      () => reportAction(selectedReport.report_id, action, selectedReport.version, returnReason.trim() || null),
      action === 'submit' ? 'Đã trình báo cáo' : action === 'approve' ? 'Đã phê duyệt báo cáo' : 'Đã trả lại báo cáo',
    );

  const onUpload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    await run(() => uploadCaseEvidence(kase.case_id, file), 'Đã tải bằng chứng');
  };

  const caseDefs = [
    { label: 'Mã vụ việc', value: kase.case_code, mono: true },
    { label: 'Trạng thái', value: <StatusBadge status={kase.status} domain="case" size="sm" /> },
    { label: 'Số cảnh báo', value: String(kase.alert_count ?? 0), mono: true },
    { label: 'Mức rủi ro', value: <RiskBadge level={riskKey(kase.risk_level || kase.alert_severity)} size="sm" /> },
    { label: 'Phụ trách', value: kase.opened_by_username || '—', mono: true },
    { label: 'Nội dung', value: kase.title || '—' },
    { label: 'Số tiền', value: fmtMoney(kase.amount, kase.currency), mono: true },
    { label: 'Mở lúc', value: fmtDateTime(kase.opened_at), mono: true },
    { label: 'Hạn xử lý', value: <SlaIndicator hoursRemaining={kase.sla_hours_remaining} target="72h điều tra" /> },
    { label: 'Kết luận', value: conclusionLabel(kase.conclusion) },
  ];

  const alertRows = (kase.alerts || []).map((a) => ({
    id: a.alert_id,
    code: a.alert_code,
    severity: a.severity,
    status: a.status,
    type: txTypeLabel(a.transaction_type),
    amount: fmtMoney(a.amount, a.currency),
    created: fmtDateTime(a.created_at),
  }));

  const alertColumns = [
    { key: 'code', header: 'Mã cảnh báo', mono: true, width: 170 },
    { key: 'severity', header: 'Rủi ro', width: 110, render: (x) => <RiskBadge level={riskKey(x.severity)} size="sm" variant="dot" /> },
    { key: 'type', header: 'Loại', width: 140 },
    { key: 'amount', header: 'Số tiền', mono: true, align: 'right' },
    { key: 'created', header: 'Tạo lúc', mono: true, width: 168 },
    { key: 'status', header: 'Trạng thái', width: 140, render: (x) => <StatusBadge status={x.status} domain="alert" size="sm" /> },
  ];

  const auditColumns = [
    { key: 'ts', header: 'Thời điểm', mono: true, width: 168, render: (x) => fmtDateTime(x.created_at) },
    { key: 'actor', header: 'Người thực hiện', mono: true, width: 128, render: (x) => x.actor_username || '—' },
    { key: 'action', header: 'Hành động', wrap: true, render: (x) => auditActionLabel(x.action) },
    { key: 'reason', header: 'Lý do', wrap: true, muted: true, render: (x) => x.reason || '—' },
  ];

  const tabs = [
    { id: 'overview', label: 'Tổng quan', icon: 'file-text' },
    { id: 'evidence', label: 'Bằng chứng', icon: 'paperclip', count: evidence.length },
    { id: 'activity', label: 'Hoạt động & kiểm toán', icon: 'scroll-text' },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <Tabs tabs={tabs} activeId={tab} onChange={setTab} variant="underline" />
      {actionError && <InlineAlert tone="danger" icon="triangle-alert" title="Không thực hiện được">{actionError}</InlineAlert>}

      {tab === 'overview' && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'flex-start' }}>
          <div style={{ flex: '2 1 460px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
            <Panel title="Hồ sơ vụ việc">
              <DefinitionList items={caseDefs} columns={2} />
            </Panel>

            <Panel title="Cảnh báo trong vụ việc" padding="none">
              <DataTable
                columns={alertColumns}
                rows={alertRows}
                density="compact"
                bare
                onRowClick={(row) => go(`/app/${roleKey}/alerts/${row.id}`)}
              />
            </Panel>

            {isAnalyst && (
              <Panel title="Tiến trình điều tra">
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {!isOpener && (
                    <InlineAlert tone="info" icon="eye">
                      Vụ việc do {kase.opened_by_username || 'Analyst khác'} phụ trách — bạn chỉ xem.
                    </InlineAlert>
                  )}

                  {perms.canStartInvestigation && (
                    <Button size="sm" variant="primary" icon="play" disabled={busy}
                      onClick={() => run(() => transitionCase(kase.case_id, 'INVESTIGATING'), 'Đã bắt đầu điều tra')}>
                      Bắt đầu điều tra
                    </Button>
                  )}

                  {perms.canConclude && (
                    <>
                      <Select
                        label="Kết luận điều tra"
                        options={CONCLUSIONS}
                        value={conclusion}
                        onChange={(e) => setConclusion(e.target.value)}
                      />
                      <Button size="sm" variant="primary" icon="arrow-up-right"
                        disabled={busy || !conclusion}
                        onClick={() => run(() => transitionCase(kase.case_id, 'PENDING_APPROVAL', conclusion), 'Đã trình kết luận')}>
                        Trình kết luận cho Compliance
                      </Button>
                    </>
                  )}

                  {kase.status === 'PENDING_APPROVAL' && (
                    <InlineAlert tone="info" icon="clock">
                      Đã trình kết luận “{conclusionLabel(kase.conclusion)}”, chờ Compliance Officer phê duyệt.
                    </InlineAlert>
                  )}

                  {kase.status === 'CLOSED' && (
                    <InlineAlert tone="success" icon="check">
                      Vụ việc đã đóng · kết luận: {conclusionLabel(kase.conclusion)}.
                    </InlineAlert>
                  )}
                </div>
              </Panel>
            )}

            {isCompliance && (
              <Panel title="Phê duyệt kết luận">
                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {kase.status === 'PENDING_APPROVAL' && (
                    <>
                      <DefinitionList
                        columns={1}
                        items={[{ label: 'Kết luận Analyst đề xuất', value: conclusionLabel(kase.conclusion) }]}
                      />
                      {isOpener ? (
                        <InlineAlert tone="info" icon="clock">
                          Bạn là người mở vụ việc này nên không thể tự phê duyệt.
                        </InlineAlert>
                      ) : (
                        <Button size="sm" variant="primary" icon="user-check" disabled={busy}
                          onClick={() => run(() => transitionCase(kase.case_id, 'CLOSED'), 'Đã phê duyệt và đóng vụ việc')}>
                          Phê duyệt kết luận & đóng vụ việc
                        </Button>
                      )}
                    </>
                  )}
                  {(kase.status === 'OPEN' || kase.status === 'INVESTIGATING') && (
                    <InlineAlert tone="info" icon="eye">
                      Analyst đang điều tra vụ việc này. Vụ việc sẽ chuyển sang bạn khi có kết luận cần phê duyệt.
                    </InlineAlert>
                  )}
                  {kase.status === 'CLOSED' && (
                    <InlineAlert tone="success" icon="check">
                      Vụ việc đã đóng · kết luận: {conclusionLabel(kase.conclusion)}.
                    </InlineAlert>
                  )}
                </div>
              </Panel>
            )}

            <ReportsPanel
              reports={reports}
              selectedId={selectedReportId}
              selectedReport={selectedReport}
              narrative={narrative}
              setNarrative={setNarrative}
              returnReason={returnReason}
              setReturnReason={setReturnReason}
              chooseReport={chooseReport}
              saveReport={saveReport}
              doReportAction={doReportAction}
              downloadPdf={(rid) => downloadReportPdf(rid)}
              roleCode={roleCode}
              currentUser={currentUser}
              perms={perms}
              busy={busy}
            />
          </div>

          <div style={{ flex: '1 1 300px', minWidth: 0, display: 'flex', flexDirection: 'column', gap: 16 }}>
            <Panel title="Khách hàng">
              <DefinitionList
                columns={1}
                items={[
                  { label: 'Khách hàng', value: kase.customer?.full_name || kase.customer_name || '—' },
                  { label: 'Mã khách hàng', value: kase.customer?.customer_code || '—', mono: true },
                  { label: 'Phân loại', value: CUSTOMER_TYPE_LABEL[kase.customer?.customer_type] || '—' },
                  { label: 'Nghề nghiệp / ngành', value: kase.customer?.occupation || '—' },
                  { label: 'Tỉnh/thành', value: kase.customer?.province_name || '—' },
                  { label: 'Mức rủi ro KH', value: CUSTOMER_RISK_LABEL[kase.customer?.risk_level] || '—' },
                ]}
              />
            </Panel>
            <Panel title="Bằng chứng" meta={`${evidence.length} tệp`}>
              {evidence.length === 0 ? (
                <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>Chưa có bằng chứng.</p>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  {evidence.slice(0, 4).map((ev) => (
                    <button
                      key={ev.evidence_id}
                      type="button"
                      onClick={() => downloadEvidence(ev.evidence_id, ev.file_name)}
                      style={{
                        textAlign: 'left', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)',
                        padding: '8px 10px', background: 'var(--surface-card)', cursor: 'pointer',
                      }}
                    >
                      <span style={{ font: '500 13px/1.4 var(--font-sans)', color: 'var(--text-primary)' }}>{ev.file_name}</span>
                      <span style={{ display: 'block', font: '400 12px/1.4 var(--font-sans)', color: 'var(--text-faint)' }}>
                        {ev.evidence_code} · {fmtSize(ev.bytes)}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </Panel>
          </div>
        </div>
      )}

      {tab === 'evidence' && (
        <Panel title="Bằng chứng" meta={`${evidence.length} tệp`}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            {perms.canUploadEvidence && (
              <div>
                <input ref={fileInput} type="file" onChange={onUpload} style={{ display: 'none' }} />
                <Button size="sm" variant="secondary" icon="paperclip" disabled={busy} onClick={() => fileInput.current?.click()}>
                  Tải tệp bằng chứng
                </Button>
                <span style={{ marginLeft: 10, font: '400 12px/1.4 var(--font-sans)', color: 'var(--text-muted)' }}>
                  Tối đa 10 MB.
                </span>
              </div>
            )}

            {evidence.length === 0 && (
              <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>Chưa có bằng chứng.</p>
            )}
            {evidence.map((ev) => (
              <div key={ev.evidence_id}
                style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 12px', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', background: 'var(--surface-card)' }}>
                <span style={{ flex: 1, minWidth: 0 }}>
                  <span style={{ font: '500 13px/1.4 var(--font-sans)' }}>{ev.file_name}</span>
                  <span style={{ display: 'block', font: '400 12px/1.4 var(--font-sans)', color: 'var(--text-faint)' }}>
                    {ev.evidence_code} · {fmtSize(ev.bytes)} · {fmtDateTime(ev.uploaded_at)}
                    {ev.uploaded_by_username ? ` · ${ev.uploaded_by_username}` : ''}
                  </span>
                </span>
                <Button size="sm" variant="ghost" icon="download" onClick={() => downloadEvidence(ev.evidence_id, ev.file_name)}>
                  Tải
                </Button>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {tab === 'activity' && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'flex-start' }}>
          <div style={{ flex: '1 1 360px', minWidth: 0 }}>
            <Panel title="Hoạt động" meta="Mới nhất trước">
              <Timeline
                items={(kase.activities || []).map((a) => ({
                  title: a.activity_type,
                  timestamp: fmtDateTime(a.created_at),
                  actor: a.actor_username || 'system',
                  role: '',
                  icon: 'dot',
                  tone: 'neutral',
                  body: a.content || '',
                }))}
              />
            </Panel>
          </div>
          <div style={{ flex: '2 1 460px', minWidth: 0 }}>
            <Panel title="Dấu vết kiểm toán" meta={`${audit.length} bản ghi`} padding="none">
              <DataTable columns={auditColumns} rows={audit} density="compact" bare />
            </Panel>
          </div>
        </div>
      )}
    </div>
  );
}

function ReportsPanel({
  reports, selectedId, selectedReport, narrative, setNarrative, returnReason, setReturnReason,
  chooseReport, saveReport, doReportAction, downloadPdf, roleCode, currentUser, perms, busy,
}) {
  const isAnalyst = roleCode === 'ANALYST';
  const isCompliance = roleCode === 'COMPLIANCE_OFFICER';
  const isDraftMode = selectedId === 'new' || (selectedReport && selectedReport.status === 'DRAFT');
  const preparedByMe = selectedReport && currentUser && selectedReport.prepared_by === currentUser.user_id;
  // Owner only, one open report at a time (logic/casePermissions.js).
  const canCreate = perms.canCreateReport;
  // Only an Analyst drafts; everyone else reads an existing report.
  const showEditor = isAnalyst ? Boolean(selectedId || reports.length === 0) && (canCreate || selectedReport) : Boolean(selectedReport);

  return (
    <Panel title="Báo cáo STR / SAR" meta={reports.length ? `${reports.length} báo cáo` : 'Chưa có báo cáo'}>
      {(reports.length > 0 || canCreate) && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
          {reports.map((r) => (
            <Button
              key={r.report_id}
              size="sm"
              variant={selectedId === r.report_id ? 'primary' : 'secondary'}
              disabled={busy}
              onClick={() => chooseReport(r)}
            >
              {r.report_code} · {reportStatusLabel(r.status)}
            </Button>
          ))}
          {canCreate && (
            <Button size="sm" variant="secondary" icon="file-plus" disabled={busy} onClick={() => chooseReport(null)}>
              Báo cáo mới
            </Button>
          )}
        </div>
      )}

      {!showEditor && reports.length === 0 && (
        <p style={{ margin: 0, font: 'var(--type-body-sm)', color: 'var(--text-muted)' }}>Chưa có báo cáo nào cho vụ việc này.</p>
      )}

      {showEditor && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <Textarea
            rows={8}
            value={narrative}
            onChange={(e) => setNarrative(e.target.value)}
            placeholder="Tóm tắt hành vi nghi ngờ và cơ sở lập báo cáo (tối thiểu 20 ký tự)."
            disabled={busy || !isAnalyst || !isDraftMode || (selectedReport && !preparedByMe)}
          />

          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
            {isAnalyst && isDraftMode && (
              <Button size="sm" variant="primary" icon="save" disabled={busy || narrative.trim().length < 20} onClick={saveReport}>
                Lưu nháp
              </Button>
            )}
            {isAnalyst && selectedReport?.status === 'DRAFT' && preparedByMe && (
              <Button size="sm" variant="secondary" icon="send" disabled={busy} onClick={() => doReportAction('submit')}>
                Trình báo cáo
              </Button>
            )}
            {isCompliance && selectedReport?.status === 'SUBMITTED' && !preparedByMe && (
              <>
                <Button size="sm" variant="primary" icon="user-check" disabled={busy} onClick={() => doReportAction('approve')}>
                  Phê duyệt & khóa
                </Button>
                <Input
                  placeholder="Lý do trả lại"
                  value={returnReason}
                  onChange={(e) => setReturnReason(e.target.value)}
                  style={{ width: 200 }}
                />
                <Button size="sm" variant="ghost" icon="undo-2" disabled={busy || returnReason.trim().length < 5} onClick={() => doReportAction('return')}>
                  Trả lại bản nháp
                </Button>
              </>
            )}
            {selectedReport?.snapshot && (
              <Button size="sm" variant="ghost" icon="file-down" disabled={busy} onClick={() => downloadPdf(selectedReport.report_id)}>
                Xuất PDF
              </Button>
            )}
          </div>
        </div>
      )}
    </Panel>
  );
}

