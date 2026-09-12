import { useCallback, useEffect, useRef, useState } from 'react';
import { getDashboardSummary, getQueueStatus, listAlerts } from '../api/endpoints.js';

// Shell-level counters for the sidebar badges and the operational summary strip.
// One /dashboard/summary call feeds both; "my alerts" needs the caller's id.
// `withQueue` (Administrator) also reads the processing-queue status, merged in
// as `summary.queue`, and refreshes it periodically for the health tiles.
const QUEUE_POLL_MS = 15_000;

export function useShellData({ authed, userId, refreshKey, withQueue = false }) {
  const [summary, setSummary] = useState(null);
  const [myAlertCount, setMyAlertCount] = useState(null);
  const [error, setError] = useState(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const reload = useCallback(async () => {
    if (!authed) return;
    try {
      const [s, mine, queue] = await Promise.all([
        getDashboardSummary(14),
        // "Cảnh báo của tôi" badge = alerts I claimed and have not finished yet.
        userId
          ? listAlerts({ assignedTo: userId, status: 'IN_REVIEW', envelope: true, limit: 1 })
          : Promise.resolve(null),
        withQueue ? getQueueStatus().catch(() => null) : Promise.resolve(null),
      ]);
      if (!mounted.current) return;
      setSummary(withQueue ? { ...s, queue } : s);
      setMyAlertCount(mine ? mine.total ?? 0 : null);
      setError(null);
    } catch (e) {
      if (mounted.current) setError(e);
    }
  }, [authed, userId, withQueue]);

  useEffect(() => {
    reload();
  }, [reload, refreshKey]);

  useEffect(() => {
    if (!withQueue) return undefined;
    const t = setInterval(() => {
      if (document.visibilityState === 'visible') reload();
    }, QUEUE_POLL_MS);
    return () => clearInterval(t);
  }, [withQueue, reload]);

  const a = summary?.alerts || {};
  const c = summary?.cases || {};
  const r = summary?.reports || {};

  return {
    summary,
    error,
    reload,
    navCounts: {
      openAlerts: a.open_count ?? null,
      myAlerts: myAlertCount,
      openCases: c.open_count ?? null,
      escalatedCases: c.pending_approval_count ?? null,
      pendingApprovals: (c.pending_approval_count ?? 0) + (r.submitted_count ?? 0) || null,
    },
  };
}

