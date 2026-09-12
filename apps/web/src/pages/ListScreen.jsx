import React, { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  FilterBar,
  SearchField,
  Select,
  DataTable,
  Pagination,
  Skeleton,
  ErrorState,
  EmptyState,
  Button,
} from '../components/index.js';
import { listConfig } from '../logic/listConfig.jsx';
import { loadList } from '../api/lists.js';
import { transactionRow } from '../api/adapters.js';
import { useAsync } from '../hooks/useAsync.js';

const PAGE_SIZE = 25;

// Operational lists reload on their own so they stay current even when the
// realtime stream (Redis) is unavailable. Paused while the tab is hidden.
const POLL_MS = 20_000;
const POLLED_LISTS = new Set(['queue', 'alerts', 'myalerts', 'transactions', 'cases', 'approvals']);

function toCsv(columns, rows) {
  const head = columns.map((c) => `"${(c.header || c.key).replace(/"/g, '""')}"`).join(',');
  const body = rows
    .map((row) =>
      columns
        .map((c) => {
          const v = row[c.key];
          const s = v == null ? '' : String(v);
          return `"${s.replace(/"/g, '""')}"`;
        })
        .join(','),
    )
    .join('\n');
  return `${head}\n${body}`;
}

function matchesLiveTransaction(row, { query, filters, view }) {
  if (view === 'flagged' && row.status !== 'FLAGGED') return false;
  if (filters.status && filters.status !== 'all' && row.status !== filters.status) return false;
  if (filters.window && filters.window !== 'all') {
    const days = { '24h': 1, '7d': 7, '30d': 30, '90d': 90 }[filters.window];
    if (days && new Date(row.occurredAt).getTime() < Date.now() - days * 86_400_000) return false;
  }
  if (!query.trim()) return true;
  const needle = query.trim().toLowerCase();
  return Object.values(row).some(
    (value) => (typeof value === 'string' || typeof value === 'number') && String(value).toLowerCase().includes(needle),
  );
}

const LIVE_ALERT_LISTS = new Set(['queue', 'alerts', 'myalerts']);

export default function ListScreen({
  cfg, roleKey, threshold, go, toast, refreshKey, currentUser, transactionEvent, alertEvent,
}) {
  const list = useMemo(
    () => listConfig(cfg.list, { threshold, roleKey, go }),
    [cfg.list, threshold, roleKey], // eslint-disable-line react-hooks/exhaustive-deps
  );

  // ?q= comes from the header search box; `t` changes on every submit.
  const [searchParams] = useSearchParams();
  const urlQuery = searchParams.get('q') || '';
  const urlStamp = searchParams.get('t') || '';

  const [query, setQuery] = useState(urlQuery);
  const [appliedQuery, setAppliedQuery] = useState(urlQuery);
  const [filters, setFilters] = useState({});
  const [view, setView] = useState(list.views[0]?.id || 'all');
  const [sort, setSort] = useState({ key: 'score', dir: 'desc' });
  const [page, setPage] = useState(1);
  const [realtimeTransactions, setRealtimeTransactions] = useState([]);
  const [liveTick, setLiveTick] = useState(0);

  // Reset transient state when switching between list screens.
  useEffect(() => {
    setQuery('');
    setAppliedQuery('');
    setFilters({});
    setView(list.views[0]?.id || 'all');
    setPage(1);
    setRealtimeTransactions([]);
  }, [cfg.list]); // eslint-disable-line react-hooks/exhaustive-deps

  // Apply a header search (declared after the reset so it wins on navigation).
  useEffect(() => {
    if (!urlQuery) return;
    setQuery(urlQuery);
    setAppliedQuery(urlQuery);
    setPage(1);
  }, [urlQuery, urlStamp]);

  // The transaction lookup remains the single familiar table. Incoming
  // WebSocket events are merged into that table rather than rendered in a
  // separate dashboard-style feed.
  useEffect(() => {
    if (cfg.list !== 'transactions' || !transactionEvent) return;
    if (transactionEvent.type === 'transaction.created' && transactionEvent.transaction?.transaction_id) {
      setRealtimeTransactions((previous) => [
        transactionEvent.transaction,
        ...previous.filter((item) => item.transaction_id !== transactionEvent.transaction.transaction_id),
      ].slice(0, 50));
    }
    if (transactionEvent.type === 'transaction.updated' && transactionEvent.transaction_id) {
      setRealtimeTransactions((previous) => previous.map((item) => (
        item.transaction_id === transactionEvent.transaction_id ? { ...item, ...transactionEvent } : item
      )));
    }
  }, [cfg.list, transactionEvent]);

  // Alert lists stay in sync with the realtime stream: any alert created or
  // changing state reloads the current page (debounced so bursts cost one call).
  // The queue is ordered by severity then oldest-first, so new alerts land at
  // the end of their risk group instead of pushing rows around under the cursor.
  useEffect(() => {
    if (!LIVE_ALERT_LISTS.has(cfg.list) || !alertEvent) return undefined;
    const t = setTimeout(() => setLiveTick((n) => n + 1), 800);
    return () => clearTimeout(t);
  }, [cfg.list, alertEvent]);

  useEffect(() => {
    if (!POLLED_LISTS.has(cfg.list)) return undefined;
    const t = setInterval(() => {
      if (document.visibilityState === 'visible') setLiveTick((n) => n + 1);
    }, POLL_MS);
    return () => clearInterval(t);
  }, [cfg.list]);

  // Debounce the free-text search so we do not fire a request per keystroke.
  useEffect(() => {
    const t = setTimeout(() => {
      setAppliedQuery(query);
      setPage(1);
    }, 280);
    return () => clearTimeout(t);
  }, [query]);

  const { data, error, loading, reload } = useAsync(
    () =>
      loadList(cfg.list, {
        query: appliedQuery,
        filters,
        view,
        page,
        pageSize: PAGE_SIZE,
        username: currentUser?.username,
        userId: currentUser?.user_id,
      }),
    [cfg.list, appliedQuery, JSON.stringify(filters), view, page, refreshKey, liveTick],
  );

  const views = data?.counts
    ? list.views.map((v) => ({ ...v, count: data.counts[v.id] ?? 0 }))
    : list.views;

  const apiRows = data?.rows || [];
  const liveRows = cfg.list === 'transactions'
    ? realtimeTransactions.map(transactionRow).filter((row) => matchesLiveTransaction(row, {
      query: appliedQuery, filters, view,
    }))
    : [];
  const liveOnlyRows = liveRows.filter((live) => !apiRows.some((row) => row.id === live.id));
  const rows = cfg.list === 'transactions' && page === 1
    ? [...liveRows, ...apiRows.filter((row) => !liveRows.some((live) => live.id === row.id))].slice(0, PAGE_SIZE)
    : apiRows;
  const total = (data?.total ?? apiRows.length) + liveOnlyRows.length;

  const onExport = () => {
    if (!rows.length) {
      toast?.({ tone: 'warning', title: 'Không có dữ liệu để xuất' });
      return;
    }
    const blob = new Blob(['﻿' + toCsv(list.columns, rows)], { type: 'text/csv;charset=utf-8' });
    const href = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = href;
    a.download = `tmfd-${cfg.list}-p${page}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
    toast?.({ title: 'Đã xuất CSV', body: `${rows.length} dòng của trang hiện tại.` });
  };

  return (
    <section style={{ display: 'flex', flexDirection: 'column', gap: 16, minWidth: 0 }}>
      <FilterBar
        views={views}
        activeView={view}
        onViewChange={(v) => {
          setView(v);
          setPage(1);
        }}
        right={
          rows.length ? (
            <Button size="sm" variant="ghost" icon="download" onClick={onExport}>
              Xuất CSV
            </Button>
          ) : null
        }
      >
        {list.search ? (
          <div style={{ flex: '1 1 220px', minWidth: 200, maxWidth: 360 }}>
            <SearchField
              width="100%"
              size="md"
              placeholder={list.search}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onClear={() => setQuery('')}
              onSubmit={(v) => {
                setAppliedQuery(v);
                setPage(1);
              }}
            />
          </div>
        ) : null}
        {list.filters.map((f) => (
          <Select
            key={f.key}
            size="sm"
            options={f.options}
            value={filters[f.key] || f.options[0].value}
            onChange={(e) => {
              setFilters((prev) => ({ ...prev, [f.key]: e.target.value }));
              setPage(1);
            }}
            wrapperStyle={{ width: 168, flex: '0 0 auto' }}
          />
        ))}
      </FilterBar>

      {loading && !data && <Skeleton variant="table" rows={8} columns={list.columns.length} />}

      {error && (
        <ErrorState
          title="Không thể tải dữ liệu"
          description={error.message || 'Đã xảy ra lỗi khi gọi máy chủ hệ thống giám sát giao dịch và phát hiện gian lận.'}
          onRetry={reload}
        />
      )}

      {!error && data && (
        <DataTable
          columns={list.columns}
          rows={rows}
          density="default"
          sort={sort}
          onSortChange={setSort}
          onRowClick={list.onRow || undefined}
          emptyState={
            <EmptyState
              icon="filter"
              title="Không có bản ghi phù hợp"
              description={
                appliedQuery.trim()
                  ? `Không tìm thấy kết quả cho “${appliedQuery.trim()}”. Thử từ khoá khác hoặc xoá bớt bộ lọc.`
                  : 'Không có bản ghi nào khớp bộ lọc hiện tại. Xoá bớt bộ lọc hoặc mở rộng khoảng thời gian.'
              }
            />
          }
          footer={
            total > PAGE_SIZE || page > 1 ? (
              <Pagination
                page={page}
                pageSize={PAGE_SIZE}
                total={total}
                onPageChange={setPage}
                hideSummary
                style={{ width: '100%', justifyContent: 'flex-end' }}
              />
            ) : null
          }
        />
      )}
    </section>
  );
}

