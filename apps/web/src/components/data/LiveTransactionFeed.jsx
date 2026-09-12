import React, { useEffect, useMemo, useState } from 'react';
import { listTransactions } from '../../api/endpoints.js';
import { txTypeLabel } from '../../api/adapters.js';
import { fmtMoney, riskKey } from '../../logic/format.js';
import { Skeleton } from '../feedback/Skeleton.jsx';
import { ErrorState } from '../feedback/ErrorState.jsx';

const FILTERS = [
  { id: 'all', label: 'Tất cả' },
  { id: 'low', label: 'Thấp' },
  { id: 'medium', label: 'Trung bình' },
  { id: 'high', label: 'Cao' },
  { id: 'critical', label: 'Nghiêm trọng' },
];

function timeOf(value) {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat('vi-VN', {
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
    timeZone: 'Asia/Ho_Chi_Minh',
  }).format(date);
}

function FeedRisk({ row }) {
  const level = riskKey(row.risk_level);
  if (row.status === 'PENDING' || row.status === 'PROCESSING') {
    return <span className="live-feed__pending"><i />Đang đánh giá</span>;
  }
  const label = { low: 'Thấp', medium: 'Trung bình', high: 'Cao', critical: 'Nghiêm trọng' }[level];
  return <span className={`live-feed__risk live-feed__risk--${level}`}><i />{label}</span>;
}

/** A bounded, newest-first view of the durable transaction stream. */
export function LiveTransactionFeed({ event, onOpen }) {
  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await listTransactions({ limit: 50, offset: 0 });
      setItems(result.items || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []); // initial REST snapshot; subsequent changes arrive over WebSocket

  useEffect(() => {
    if (!event) return;
    if (event.type === 'transaction.created' && event.transaction?.transaction_id) {
      setItems((previous) => [event.transaction, ...previous.filter((x) => x.transaction_id !== event.transaction.transaction_id)].slice(0, 50));
    }
    if (event.type === 'transaction.updated' && event.transaction_id) {
      setItems((previous) => previous.map((x) => x.transaction_id === event.transaction_id ? { ...x, ...event } : x));
    }
  }, [event]);

  const rows = useMemo(
    () => items.filter((row) => filter === 'all' || (row.risk_level && riskKey(row.risk_level) === filter)),
    [items, filter],
  );

  return (
    <section className="live-feed" aria-label="Live feed giao dịch">
      <div className="live-feed__toolbar">
        <div className="live-feed__title"><span className="live-feed__signal" />Live feed giao dịch</div>
        <div className="live-feed__filters" role="tablist" aria-label="Lọc theo mức rủi ro">
          {FILTERS.map((option) => (
            <button key={option.id} type="button" role="tab" aria-selected={filter === option.id}
              className={filter === option.id ? 'is-active' : ''} onClick={() => setFilter(option.id)}>{option.label}</button>
          ))}
        </div>
        <span className="live-feed__state"><i />Trực tiếp</span>
      </div>

      {loading && <Skeleton variant="table" rows={7} columns={6} />}
      {error && <ErrorState title="Không tải được live feed" description={error.message} onRetry={load} />}
      {!loading && !error && (
        <div className="live-feed__table-wrap">
          <table className="live-feed__table">
            <thead><tr><th>Mã GD</th><th>Thời gian</th><th>Số tiền</th><th>Loại</th><th>Khách hàng</th><th>Mức rủi ro</th></tr></thead>
            <tbody>{rows.length ? rows.map((row) => (
              <tr key={row.transaction_id} onClick={() => onOpen?.(row.transaction_id)}>
                <td className="live-feed__id">{row.transaction_ref || '—'}</td>
                <td className="live-feed__time">{timeOf(row.occurred_at)}</td>
                <td className="live-feed__amount">{fmtMoney(row.amount, row.currency)}</td>
                <td>{txTypeLabel(row.transaction_type)}</td>
                <td>{row.customer_name || '—'}</td>
                <td><FeedRisk row={row} /></td>
              </tr>
            )) : <tr><td className="live-feed__empty" colSpan="6">Không có giao dịch thuộc mức rủi ro này.</td></tr>}</tbody>
          </table>
        </div>
      )}
    </section>
  );
}

