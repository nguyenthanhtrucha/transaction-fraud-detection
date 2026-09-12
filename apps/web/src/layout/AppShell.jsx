import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  SidebarNav,
  SearchField,
  RoleBadge,
  Breadcrumb,
  Badge,
  Button,
  InlineAlert,
  ChangeReasonDialog,
  StatusBadge,
} from '../components/index.js';
import { riskKey } from '../logic/format.js';

import { NAV_BY_ROLE } from '../config/app.js';
import { KpiCell, LiveClock } from './KpiCell.jsx';
import UserAvatar from './UserAvatar.jsx';
import { ThemeToggle } from './ThemeToggle.jsx';
const ProfilePage = lazy(() => import('../pages/ProfilePage.jsx'));

// Heading above the KPI strip on each dashboard.
const OVERVIEW_TITLE = {
  analystDash: 'Tổng quan cảnh báo',
  // Page title is already "Tổng quan tuân thủ" — don't repeat it.
  complianceDash: 'Tổng quan',
  effectiveness: 'Tổng quan hiệu quả',
  // The page title "Tổng quan quản trị" already says it — no second heading.
  adminDash: null,
  health: 'Tình trạng vận hành',
  threshold: 'Cấu hình hiện hành',
};
import { screenConfig } from '../logic/screenConfig.js';
import { summaryFor } from '../logic/summary.js';
import { pageActions } from '../logic/pageActions.js';
import { useToast } from '../app/toast.jsx';
import { useAuth } from '../auth/AuthContext.jsx';
import { useSystemConfig } from '../config/system.jsx';
import { useElementWidth } from './useElementWidth.js';
import { useShellData } from './useShellData.js';
import RealtimeToast from './RealtimeToast.jsx';
import { connectAlertStream } from '../api/ws.js';
import { acknowledgeAlert, dismissAlert, openCaseFromAlert } from '../api/endpoints.js';
const ListScreen = lazy(() => import('../pages/ListScreen.jsx'));
const DashScreen = lazy(() => import('../pages/DashScreen.jsx'));
const ThresholdConfig = lazy(() => import('../pages/ThresholdConfig.jsx'));
const AlertDetail = lazy(() => import('../pages/AlertDetail.jsx'));
const TransactionDetail = lazy(() => import('../pages/TransactionDetail.jsx'));
const CaseWorkspace = lazy(() => import('../pages/CaseWorkspace.jsx'));
const CreatePage = lazy(() => import('../pages/CreatePage.jsx'));
const RuleDetail = lazy(() => import('../pages/RuleDetail.jsx'));
const ReportDetail = lazy(() => import('../pages/ReportDetail.jsx'));
const AdminRecordDetail = lazy(() => import('../pages/AdminRecordDetail.jsx'));
const Placeholder = lazy(() => import('../pages/Placeholder.jsx'));

// Confirm dialog for the one header action that changes state with a reason.
const CONFIRM = {
  'dismiss-alert': {
    tone: 'danger',
    icon: 'circle-slash',
    title: 'Bỏ qua cảnh báo',
    description:
      'Cảnh báo sẽ chuyển sang trạng thái đã bỏ qua và rời khỏi danh sách cần xử lý.',
    reasons: ['Khớp hồ sơ giao dịch đã biết', 'Trùng cảnh báo khác', 'Sai định danh', 'Rủi ro thấp sau rà soát'],
    confirmLabel: 'Bỏ qua cảnh báo',
  },
};

function SidebarFooter({ user, label, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      title="Thông tin tài khoản"
      style={{
        display: 'flex', alignItems: 'center', gap: 8, minWidth: 0, width: '100%',
        padding: 0, border: 'none', background: 'transparent', cursor: 'pointer', textAlign: 'left',
      }}
    >
      <UserAvatar user={user} size={30} />
      <span style={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <span style={{ font: '600 14px/1.35 var(--font-sans)', color: 'var(--chrome-fg-strong)' }}>{user?.username || ''}</span>
        <span style={{ font: '400 12px/1.35 var(--font-sans)', color: 'var(--chrome-fg-dim)' }}>{label}</span>
      </span>
    </button>
  );
}

export default function AppShell() {
  const { roleKey: urlRoleKey, screen = 'dashboard', id } = useParams();
  const navigate = useNavigate();
  const go = useCallback((path) => navigate(path), [navigate]);

  const { user, role: roleCode, roleKey, roleLabel } = useAuth();
  const { threshold, riskLevels, reload: reloadConfig } = useSystemConfig();
  const toast = useToast();

  const [refreshKey, setRefreshKey] = useState(0);
  const bump = useCallback(() => setRefreshKey((n) => n + 1), []);
  // Realtime alert notice: newest-first items (kept short) + a running total.
  const [newAlerts, setNewAlerts] = useState({ items: [], total: 0 });
  const [alertEvent, setAlertEvent] = useState(null);
  const [caseEvent, setCaseEvent] = useState(null);
  const [transactionEvent, setTransactionEvent] = useState(null);
  // The alert open on the detail screen — drives which header actions are valid.
  const [alertRecord, setAlertRecord] = useState(null);
  // Business code of the record open on a detail screen (TXN-…, CASE-…, STR-…);
  // replaces the generic title so people never see a raw UUID.
  const [recordCode, setRecordCode] = useState(null);
  const [headerQuery, setHeaderQuery] = useState('');

  const shell = useShellData({
    authed: Boolean(user), userId: user?.user_id, refreshKey, withQueue: roleCode === 'ADMIN',
  });

  // The WS handler is bound once; read the latest route / shell through refs.
  const onQueueRef = useRef(false);
  onQueueRef.current = screen === 'alerts' && !id;
  const shellRef = useRef(shell);
  shellRef.current = shell;
  const shellTimer = useRef(null);
  const reloadShellSoon = useCallback(() => {
    clearTimeout(shellTimer.current);
    shellTimer.current = setTimeout(() => shellRef.current.reload(), 500);
  }, []);
  useEffect(() => () => clearTimeout(shellTimer.current), []);

  // Keep the URL role slug consistent with the authenticated identity.
  useEffect(() => {
    if (roleKey && urlRoleKey && urlRoleKey !== roleKey) {
      navigate(`/app/${roleKey}/${screen}${id ? `/${id}` : ''}`, { replace: true });
    }
  }, [roleKey, urlRoleKey, screen, id, navigate]);

  // One authenticated stream drives every live surface: sidebar badges, summary
  // tiles, the alert lists (via `alertEvent`) and the transaction feed. Nothing
  // waits for a click — counts and tables stay in sync on their own.
  useEffect(() => {
    if (!user) return undefined;
    const disconnect = connectAlertStream((evt) => {
      if (evt.type === 'transaction.created' || evt.type === 'transaction.updated') {
        setTransactionEvent({ ...evt, receivedAt: Date.now() });
      }
      if (evt.type === 'alert.created' || evt.type === 'alert.updated') {
        setAlertEvent({ ...evt, receivedAt: Date.now() });
        reloadShellSoon();
      } else if (evt.type === 'case.updated' || evt.type === 'case.opened' || evt.type === 'report.updated') {
        setCaseEvent({ ...evt, receivedAt: Date.now() });
        reloadShellSoon();
      }
      if (evt.type === 'alert.created' && evt.alert_id && !onQueueRef.current) {
        // On the queue itself the table already shows it; elsewhere, notify.
        setNewAlerts((prev) => ({
          items: [
            {
              id: evt.alert_id,
              code: evt.alert_code,
              score: evt.risk_score,
              level: evt.risk_level ? riskKey(evt.risk_level) : null,
            },
            ...prev.items.filter((it) => it.id !== evt.alert_id),
          ].slice(0, 10),
          total: prev.total + 1,
        }));
      }
      if (evt.type === 'alert.updated' && evt.alert_id && evt.status !== 'OPEN') {
        // Someone picked it up — it is no longer "new work" for this analyst.
        setNewAlerts((prev) => {
          if (!prev.items.some((it) => it.id === evt.alert_id)) return prev;
          const items = prev.items.filter((it) => it.id !== evt.alert_id);
          return { items, total: items.length ? Math.max(items.length, prev.total - 1) : 0 };
        });
      }
    });
    return disconnect;
  }, [user, reloadShellSoon]);

  // Arriving on the live queue clears the notice — the table is the source.
  useEffect(() => {
    if (screen === 'alerts' && !id) setNewAlerts({ items: [], total: 0 });
  }, [screen, id]);

  // Forget the previous alert's state as soon as the route changes.
  useEffect(() => {
    setAlertRecord(null);
    setRecordCode(null);
  }, [screen, id]);

  const route = { roleKey, screen, id: id || null };
  const cfg = useMemo(() => screenConfig(route), [roleKey, screen, id]);
  const detailCode = recordCode || (cfg.kind === 'alertDetail' ? alertRecord?.alert_code : null);
  const pageTitle = detailCode || cfg.title;
  const breadcrumb = cfg.breadcrumb && detailCode
    ? [cfg.breadcrumb[0], { label: detailCode, mono: true }]
    : cfg.breadcrumb;

  const isAdminReadOnly = roleCode === 'ADMIN' && (screen === 'alerts' || screen === 'cases');

  const [collapsed, setCollapsed] = useState(false);
  const [barRef, barWidth] = useElementWidth();
  const showAccountLabel = barWidth >= 900;

  const summary = cfg.summary
    ? summaryFor(cfg.summary, threshold, {
        dash: shell.summary,
        navCounts: shell.navCounts,
        riskLevels,
      })
    : [];
  const actions = pageActions(cfg, roleCode, isAdminReadOnly, {
    alert: cfg.kind === 'alertDetail' ? alertRecord : null,
    userId: user?.user_id,
  });

  const [dialog, setDialog] = useState(null);
  const [reason, setReason] = useState('');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  const closeDialog = () => {
    setDialog(null);
    setReason('');
    setNote('');
  };

  const navSections = useMemo(() => {
    const counts = shell.navCounts;
    return (NAV_BY_ROLE[roleCode] || []).map((section) => ({
      ...section,
      items: section.items.map((item) => {
        const count = item.countKey ? counts[item.countKey] : undefined;
        return count == null ? { ...item, count: undefined } : { ...item, count };
      }),
    }));
  }, [roleCode, shell.navCounts]);

  // Header search: on a list screen it searches that list; elsewhere it looks up
  // transactions (id, account, customer) — or alerts for Administrator, who has
  // no transaction screen. The `t` stamp re-runs the same query when resubmitted.
  const submitSearch = (value) => {
    const q = String(value ?? headerQuery).trim();
    if (!q) return;
    const target = cfg.kind === 'list' && !id ? screen : roleCode === 'ADMIN' ? 'alerts' : 'transactions';
    go(`/app/${roleKey}/${target}?q=${encodeURIComponent(q)}&t=${Date.now()}`);
  };

  const runAction = useCallback(
    async (action) => {
      switch (action) {
        case 'refresh':
          bump();
          shell.reload();
          toast({ title: 'Đã làm mới', body: 'Dữ liệu được tải lại từ máy chủ.' });
          return;
        case 'create':
          go(`/app/${roleKey}/${screen}/new`);
          return;
        case 'take-alert':
          if (cfg.kind !== 'alertDetail' || !id) {
            toast({ title: 'Nhận cảnh báo', body: 'Mở một cảnh báo trong danh sách rồi chọn “Nhận cảnh báo”.' });
            return;
          }
          setBusy(true);
          try {
            await acknowledgeAlert(id);
            toast({ title: 'Đã nhận cảnh báo', body: 'Cảnh báo chuyển sang “Cảnh báo của tôi”.' });
            bump();
            shell.reload();
          } catch (e) {
            toast({ tone: 'danger', title: 'Không nhận được cảnh báo', body: e.message });
          } finally {
            setBusy(false);
          }
          return;
        case 'open-case':
          if (alertRecord?.case_id) go(`/app/${roleKey}/cases/${alertRecord.case_id}`);
          return;
        case 'create-case-from-alert':
          if (!id) return;
          setBusy(true);
          try {
            const res = await openCaseFromAlert(id);
            toast({ title: 'Đã tạo vụ việc', body: `Vụ việc ${res.case_code} được mở từ cảnh báo.` });
            bump();
            shell.reload();
            go(`/app/${roleKey}/cases/${res.case_id}`);
          } catch (e) {
            toast({ tone: 'danger', title: 'Không tạo được vụ việc', body: e.message });
          } finally {
            setBusy(false);
          }
          return;
        default:
          if (CONFIRM[action]) setDialog({ ...CONFIRM[action], key: action });
      }
    },
    [alertRecord, bump, cfg.kind, go, id, roleKey, screen, shell, toast],
  );

  const confirmDialog = async () => {
    const d = dialog;
    if (!d) return;
    if (d.key === 'dismiss-alert') {
      const text = (reason || '').trim();
      if (text.length < 5) return;
      setBusy(true);
      try {
        await dismissAlert(id, note.trim() ? `${text} — ${note.trim()}` : text);
        closeDialog();
        toast({ title: 'Đã bỏ qua cảnh báo', body: 'Cảnh báo đã rời khỏi danh sách cần xử lý.' });
        bump();
        shell.reload();
        go(`/app/${roleKey}/alerts`);
      } catch (e) {
        toast({ tone: 'danger', title: 'Không bỏ qua được', body: e.message });
      } finally {
        setBusy(false);
      }
    }
  };

  const openProfile = () => go(`/app/${roleKey}/profile`);

  const screenBody = () => {
    const common = {
      route,
      cfg,
      roleKey,
      roleCode,
      threshold,
      go,
      isAdminReadOnly,
      toast,
      refreshKey,
      transactionEvent,
      alertEvent,
      caseEvent,
      onAlertLoaded: setAlertRecord,
      onRecordCode: setRecordCode,
      reloadShell: () => {
        bump();
        shell.reload();
        reloadConfig();
      },
      currentUser: user,
    };
    switch (cfg.kind) {
      case 'list':
        return <ListScreen {...common} />;
      case 'dash':
        return cfg.dash === 'threshold' ? <ThresholdConfig {...common} /> : <DashScreen {...common} />;
      case 'create':
        return <CreatePage {...common} />;
      case 'alertDetail':
        return <AlertDetail {...common} />;
      case 'txnDetail':
        return <TransactionDetail {...common} />;
      case 'caseWorkspace':
        return <CaseWorkspace {...common} />;
      case 'ruleDetail':
        return <RuleDetail {...common} />;
      case 'reportDetail':
        return <ReportDetail {...common} />;
      case 'adminRecord':
        return <AdminRecordDetail {...common} />;
      case 'profile':
        return <ProfilePage {...common} />;
      default:
        return <Placeholder {...common} />;
    }
  };

  return (
    <div
      style={{
        display: 'flex',
        height: '100vh',
        overflow: 'hidden',
        fontFamily: 'var(--font-sans)',
        color: 'var(--text-primary)',
        background: 'var(--chrome-bg)',
      }}
    >
      <div style={{ display: 'flex', flex: '0 0 auto', background: 'var(--chrome-bg)' }}>
        <SidebarNav
          sections={navSections}
          activeId={screen}
          onSelect={(navId) => go(`/app/${roleKey}/${navId}`)}
          logoSrc="images/logo.svg"
          logoHeight={30}
          collapsed={collapsed}
          footer={<SidebarFooter user={user} label={roleLabel} onClick={openProfile} />}
        />
      </div>

      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          flex: 1,
          minWidth: 0,
          margin: '10px 10px 10px 0',
          // Khung làm việc: trắng trong suốt (sáng) / than chì (tối) — token theo theme.
          background: 'var(--shell-frame)',
          backdropFilter: 'blur(10px)',
          border: '1px solid var(--chrome-border)',
          borderRadius: 'var(--radius-shell)',
          overflow: 'hidden',
        }}
      >
        <header
          ref={barRef}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 16,
            height: 56,
            flex: '0 0 auto',
            padding: '0 32px',
            background: 'transparent',
            borderBottom: '1px solid var(--border-subtle)',
          }}
        >
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? 'Mở rộng thanh điều hướng' : 'Thu gọn thanh điều hướng'}
            title={collapsed ? 'Mở rộng' : 'Thu gọn'}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: 30,
              height: 30,
              flex: '0 0 auto',
              border: '1px solid transparent',
              borderRadius: 'var(--radius-xs)',
              background: 'transparent',
              color: 'var(--text-muted)',
              cursor: 'pointer',
            }}
          >
            <span style={{ font: '600 15px/1 var(--font-mono)' }}>{collapsed ? '»' : '«'}</span>
          </button>

          <div className="shell-search" style={{ flex: '1 1 480px', minWidth: 0, maxWidth: 620 }}>
            <SearchField
              width="100%"
              placeholder="Mã cảnh báo, mã giao dịch, khách hàng, tài khoản, vụ việc"
              value={headerQuery}
              onChange={(e) => setHeaderQuery(e.target.value)}
              onClear={() => setHeaderQuery('')}
              onSubmit={submitSearch}
            />
          </div>
          <span style={{ flex: '1 1 0', minWidth: 8 }} />

          <ThemeToggle />
          <RoleBadge role={roleCode} size="sm" readOnly={isAdminReadOnly} />

          <button
            type="button"
            onClick={openProfile}
            title="Thông tin tài khoản"
            aria-label="Thông tin tài khoản"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              flex: '0 0 auto',
              height: 40,
              padding: '0 12px 0 4px',
              border: '1px solid transparent',
              borderRadius: 'var(--radius-pill)',
              background: 'transparent',
              cursor: 'pointer',
            }}
          >
            <UserAvatar user={user} size={32} />
            {showAccountLabel && (
              <span style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 2, whiteSpace: 'nowrap' }}>
                <span style={{ font: '600 14px/1 var(--font-sans)', color: 'var(--text-primary)' }}>
                  {user?.username}
                </span>
                <span style={{ font: '400 12px/1 var(--font-sans)', color: 'var(--text-muted)' }}>{roleLabel}</span>
              </span>
            )}
          </button>
        </header>

        <div style={{ flex: 1, overflowY: 'auto', background: 'transparent' }}>
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 6,
              padding: '24px 32px 0',
              background: 'transparent',
              borderBottom: '1px solid var(--border-subtle)',
            }}
          >
            {breadcrumb && (
              <Breadcrumb
                items={breadcrumb}
                onNavigate={(item, i) => {
                  if (i === 0) go(`/app/${roleKey}/${screen}`);
                }}
              />
            )}
            <div
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                justifyContent: 'space-between',
                gap: 24,
                flexWrap: 'wrap',
                paddingBottom: 18,
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', minWidth: 0 }}>
                <h1 style={{ margin: 0, font: '600 22px/1.3 var(--font-sans)', letterSpacing: '-.01em' }}>
                  {pageTitle}
                </h1>
                {(cfg.chips || []).map((chip, i) => (
                  <Badge key={i} tone={chip.tone} mono={chip.mono} size="sm">
                    {chip.label}
                  </Badge>
                ))}
                {cfg.kind === 'alertDetail' && alertRecord && (
                  <>
                    <StatusBadge status={alertRecord.status} domain="alert" size="sm" />
                    {alertRecord.status === 'IN_REVIEW' && alertRecord.assignee_username && (
                      <span style={{ font: '400 12px/1 var(--font-sans)', color: 'var(--text-muted)' }}>
                        {alertRecord.assigned_to === user?.user_id
                          ? 'Bạn đang xử lý'
                          : `Đang do ${alertRecord.assignee_username} xử lý`}
                      </span>
                    )}
                  </>
                )}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                {actions.map((act, i) => (
                  <Button
                    key={i}
                    size="md"
                    variant={act.variant}
                    icon={act.icon}
                    disabled={act.disabled || busy}
                    loading={busy && act.variant === 'primary'}
                    onClick={() => runAction(act.action)}
                  >
                    {act.label}
                  </Button>
                ))}
              </div>
            </div>
          </div>

          <div
            style={{
              padding: '28px 32px 64px',
              maxWidth: 1400,
              margin: '0 auto',
              display: 'flex',
              flexDirection: 'column',
              gap: 24,
            }}
          >
            {isAdminReadOnly && (
              <InlineAlert tone="info" icon="eye" title="Chế độ chỉ đọc">
                Administrator xem màn hình này để đối chiếu cấu hình. Hành động nghiệp vụ thuộc về Analyst và Compliance Officer.
              </InlineAlert>
            )}

            {shell.error && (
              <InlineAlert tone="danger" icon="triangle-alert" title="Không tải được số liệu tổng hợp">
                {shell.error.message}
              </InlineAlert>
            )}

            {summary.length > 0 && (
              <section style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap' }}>
                  {OVERVIEW_TITLE[cfg.summary] === null ? (
                    <span />
                  ) : (
                    <h2 style={{ margin: 0, font: '700 24px/1.2 var(--font-sans)', color: 'var(--text-primary)' }}>
                      {OVERVIEW_TITLE[cfg.summary] || 'Tổng quan'}
                    </h2>
                  )}
                  <LiveClock />
                </div>
                <div
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fit,minmax(230px,1fr))',
                    gap: 18,
                  }}
                >
                  {summary.map((cell, i) => (
                    <KpiCell key={i} cell={cell} />
                  ))}
                </div>
              </section>
            )}

          <Suspense fallback={<div role="status" aria-live="polite" style={{ padding: 24 }}>Đang tải dữ liệu màn hình…</div>}>
            {screenBody()}
          </Suspense>
          </div>
        </div>
      </div>

      <RealtimeToast
        items={newAlerts.items}
        total={newAlerts.total}
        onOpen={(alertId) => {
          // Open that exact alert; drop it from the notice, keep the rest.
          setNewAlerts((prev) => {
            const items = prev.items.filter((it) => it.id !== alertId);
            return { items, total: items.length ? prev.total - 1 : 0 };
          });
          go(`/app/${roleKey}/alerts/${alertId}`);
        }}
        onViewQueue={() => {
          setNewAlerts({ items: [], total: 0 });
          go(`/app/${roleKey}/alerts`);
        }}
        onDismiss={() => setNewAlerts({ items: [], total: 0 })}
      />

      <ChangeReasonDialog
        open={!!dialog}
        tone={dialog?.tone}
        icon={dialog?.icon}
        title={dialog?.title || ''}
        description={dialog?.description}
        reasons={dialog?.reasons || []}
        reason={reason}
        note={note}
        confirmLabel={dialog?.confirmLabel || 'Xác nhận'}
        versionNote={null}
        onReasonChange={(e) => setReason(e.target.value)}
        onNoteChange={(e) => setNote(e.target.value)}
        onConfirm={confirmDialog}
        onClose={closeDialog}
      />
    </div>
  );
}

