// Per-screen list loaders. Each returns { rows, total } for <ListScreen>.
// Small lists are fetched whole and filtered client-side; transactions and audit
// logs are paginated/filtered server-side.
import * as api from './endpoints.js';
import {
  alertRow, approvalRowFromCase, approvalRowFromReport, auditRow, caseRow,
  reportRow, ruleRow, transactionRow, userRow, watchlistRow,
} from './adapters.js';
import { ROLE_PERMS } from '../config/rbac.js';

const LEVEL_TO_SEVERITY = { critical: 'CRITICAL', high: 'HIGH', medium: 'MEDIUM', low: 'LOW' };

// "Cảnh báo của tôi" stages → alert statuses.
const MY_STAGE = {
  active: ['IN_REVIEW'],
  escalated: ['ESCALATED', 'CLOSED'],
  dismissed: ['DISMISSED'],
};

function severityCounts(bySeverity = {}) {
  const counts = {
    critical: bySeverity.CRITICAL || 0,
    high: bySeverity.HIGH || 0,
    medium: bySeverity.MEDIUM || 0,
    low: bySeverity.LOW || 0,
  };
  counts.all = counts.critical + counts.high + counts.medium + counts.low;
  return counts;
}
const WATCH_TYPE = { customer: 'CUSTOMER', account: 'ACCOUNT', device: 'DEVICE', ip: 'IP', country: 'COUNTRY' };

const clean = (v) => (v && v !== 'all' ? v : undefined);
const norm = (r) => (r === 'ADMINISTRATOR' ? 'ADMIN' : r);

function textMatch(row, query) {
  if (!query) return true;
  const q = query.trim().toLowerCase();
  if (!q) return true;
  return Object.values(row).some(
    (v) => (typeof v === 'string' || typeof v === 'number') && String(v).toLowerCase().includes(q),
  );
}

function paginate(rows, page, pageSize) {
  const start = (page - 1) * pageSize;
  return { rows: rows.slice(start, start + pageSize), total: rows.length };
}

export async function loadList(kind, ctx) {
  const { query = '', filters = {}, view, page = 1, pageSize = 25, username, userId } = ctx;

  switch (kind) {
    // Alert lists are filtered, searched and paginated server-side.
    //  queue    — the analyst work queue: only OPEN (nobody has picked it up yet).
    //             Views are risk levels, with live counts per level.
    //  myalerts — alerts assigned to me, split by stage.
    //  alerts   — full reconciliation list (Compliance / Admin), any status.
    case 'queue':
    case 'alerts':
    case 'myalerts': {
      const params = {
        q: query.trim() || undefined,
        envelope: true,
        limit: pageSize,
        offset: (page - 1) * pageSize,
      };
      if (kind === 'myalerts') {
        params.assignedTo = userId;
        params.status = MY_STAGE[view] || MY_STAGE.active;
        params.severity = LEVEL_TO_SEVERITY[filters.level];
      } else {
        params.status = kind === 'queue' ? 'OPEN' : clean(filters.status);
        params.severity = LEVEL_TO_SEVERITY[view];
      }
      const data = await api.listAlerts(params);
      return {
        rows: (data.items || []).map(alertRow),
        total: data.total ?? 0,
        counts: kind === 'myalerts' ? null : severityCounts(data.by_severity),
      };
    }

    case 'transactions': {
      const offset = (page - 1) * pageSize;
      const data = await api.listTransactions({
        q: query || undefined,
        status: clean(filters.status),
        window: clean(filters.window),
        flagged: view === 'flagged' ? true : undefined,
        limit: pageSize,
        offset,
      });
      return { rows: (data.items || []).map(transactionRow), total: data.total ?? 0 };
    }

    case 'cases': {
      let rows = (await api.listCases({ limit: 200 })).map(caseRow);
      if (clean(filters.status)) rows = rows.filter((r) => r.status === filters.status);
      if (view === 'mine' && username) rows = rows.filter((r) => r.owner === username);
      if (view === 'escalated') rows = rows.filter((r) => r.status === 'PENDING_APPROVAL');
      if (view === 'closed') rows = rows.filter((r) => r.status === 'CLOSED');
      rows = rows.filter((r) => textMatch(r, query));
      return paginate(rows, page, pageSize);
    }

    case 'approvals': {
      const [cases, reports] = await Promise.all([api.listCases({ limit: 200 }), api.listReports()]);
      const rows = [
        ...cases.filter((c) => c.status === 'PENDING_APPROVAL').map(approvalRowFromCase),
        ...reports.filter((r) => r.status === 'SUBMITTED').map(approvalRowFromReport),
      ].filter((r) => textMatch(r, query));
      return paginate(rows, page, pageSize);
    }

    case 'reports': {
      let rows = (await api.listReports()).map(reportRow);
      if (clean(filters.status)) rows = rows.filter((r) => r.status === filters.status);
      rows = rows.filter((r) => textMatch(r, query));
      return paginate(rows, page, pageSize);
    }

    case 'audit': {
      const offset = (page - 1) * pageSize;
      const raw = await api.listAuditLogs({
        q: query || undefined,
        role: filters.role && filters.role !== 'all' ? norm(filters.role) : undefined,
        limit: pageSize,
        offset,
      });
      const rows = raw.map(auditRow);
      // The audit endpoint does not return a grand total; keep "next" available
      // while full pages come back.
      const total = offset + rows.length + (rows.length === pageSize ? pageSize : 0);
      return { rows, total };
    }

    case 'rules': {
      let rows = (await api.listRules()).map(ruleRow);
      if (clean(filters.group)) rows = rows.filter((r) => r.group === filters.group);
      if (view === 'active') rows = rows.filter((r) => r.isActive);
      rows = rows.filter((r) => textMatch(r, query));
      return paginate(rows, page, pageSize);
    }

    case 'watchlist': {
      let rows = (await api.listWatchlist({
        q: query || undefined,
        entityType: filters.type && filters.type !== 'all' ? WATCH_TYPE[filters.type] : undefined,
        limit: 200,
      })).map(watchlistRow);
      if (view === 'active') rows = rows.filter((r) => r.isActive);
      return paginate(rows, page, pageSize);
    }

    case 'users': {
      let rows = (await api.listUsers({
        role: filters.role && filters.role !== 'all' ? norm(filters.role) : undefined,
        q: query || undefined,
        limit: 200,
      })).map(userRow);
      if (view === 'active') rows = rows.filter((r) => r.isActive);
      return paginate(rows, page, pageSize);
    }

    case 'roles': {
      // The permission matrix is static; member counts come from the live user list.
      const users = await api.listUsers({ limit: 200 }).catch(() => []);
      const rows = ROLE_PERMS.map((r) => ({
        ...r,
        members: String(users.filter((u) => norm(u.role) === r.id).length),
      }));
      return { rows, total: rows.length };
    }

    default:
      return { rows: [], total: 0 };
  }
}

