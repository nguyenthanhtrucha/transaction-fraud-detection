import React, { useMemo, useState } from 'react';
import { Panel, Button, InlineAlert, Input } from '../components/index.js';
import { useSystemConfig } from '../config/system.jsx';
import { updateConfig } from '../api/endpoints.js';

// One compact row: coloured dot · label · small number box · unit.
function PointField({ label, dot, value, unit, step, disabled, onChange }) {
  return (
    <label
      style={{
        display: 'flex', alignItems: 'center', gap: 12, padding: '10px 14px',
        background: 'var(--n-25)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-lg)',
      }}
    >
      {dot && <span style={{ width: 10, height: 10, flex: '0 0 auto', borderRadius: '50%', background: dot }} />}
      <span style={{ flex: 1, minWidth: 0, font: '500 15px/1.3 var(--font-sans)', color: 'var(--text-primary)' }}>{label}</span>
      <Input
        type="number"
        step={step}
        value={value}
        onChange={onChange}
        disabled={disabled}
        style={{ width: 84, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}
      />
      <span style={{ width: 34, font: '400 14px/1 var(--font-sans)', color: 'var(--text-muted)' }}>{unit}</span>
    </label>
  );
}

// Admin "Ngưỡng & trọng số" screen — reads/writes the backend system_config store.
export default function ThresholdConfig({ roleCode, toast, reloadShell }) {
  const { threshold, riskLevels, weights, versions, reload, loading } = useSystemConfig();
  const canEdit = roleCode === 'ADMIN';

  const [draft, setDraft] = useState({});
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const val = (k, fallback) => (draft[k] !== undefined ? draft[k] : fallback);
  const set = (k) => (e) => setDraft((d) => ({ ...d, [k]: e.target.value }));

  const dirtyGroups = useMemo(() => {
    const g = new Set();
    Object.keys(draft).forEach((k) => {
      if (k === 'alert_threshold') g.add('alert_threshold');
      else if (['medium', 'high', 'critical'].includes(k)) g.add('risk_levels');
      else if (['TM', 'FRD', 'WL'].includes(k)) g.add('group_weights');
    });
    return [...g];
  }, [draft]);

  const num = (v) => {
    const n = Number(v);
    return Number.isFinite(n) ? n : null;
  };

  async function save() {
    setError('');
    if (reason.trim().length < 5) {
      setError('Cần nhập lý do thay đổi (tối thiểu 5 ký tự).');
      return;
    }
    setBusy(true);
    try {
      for (const key of dirtyGroups) {
        let value;
        if (key === 'alert_threshold') value = num(val('alert_threshold', threshold));
        else if (key === 'risk_levels') {
          value = {
            medium: num(val('medium', riskLevels.medium)),
            high: num(val('high', riskLevels.high)),
            critical: num(val('critical', riskLevels.critical)),
          };
        } else {
          value = {
            TM: num(val('TM', weights.TM)),
            FRD: num(val('FRD', weights.FRD)),
            WL: num(val('WL', weights.WL)),
          };
        }
        // eslint-disable-next-line no-await-in-loop
        await updateConfig(key, value, versions[key] ?? 0, reason.trim());
      }
      setDraft({});
      setReason('');
      await reload();
      reloadShell?.();
      toast?.({ title: 'Đã lưu cấu hình' });
    } catch (e) {
      setError(e.message || 'Không lưu được cấu hình');
    } finally {
      setBusy(false);
    }
  }

  const off = !canEdit || busy || loading;
  const column = { display: 'flex', flexDirection: 'column', gap: 10 };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {!canEdit && (
        <InlineAlert tone="info" icon="eye" title="Chỉ đọc">
          Chỉ tài khoản Administrator được thay đổi ngưỡng và trọng số.
        </InlineAlert>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit,minmax(320px,1fr))', gap: 16, alignItems: 'start' }}>
        <Panel title="Ngưỡng tạo cảnh báo">
          <div style={column}>
            <PointField
              label="Tạo cảnh báo từ"
              dot="var(--accent)"
              value={val('alert_threshold', threshold)}
              unit="điểm"
              disabled={off}
              onChange={set('alert_threshold')}
            />
          </div>
        </Panel>

        <Panel title="Ngưỡng mức rủi ro">
          <div style={column}>
            <PointField label="Trung bình từ" dot="var(--risk-med-solid)" value={val('medium', riskLevels.medium)} unit="điểm" disabled={off} onChange={set('medium')} />
            <PointField label="Cao từ" dot="var(--risk-high-solid)" value={val('high', riskLevels.high)} unit="điểm" disabled={off} onChange={set('high')} />
            <PointField label="Nghiêm trọng từ" dot="var(--risk-crit-solid)" value={val('critical', riskLevels.critical)} unit="điểm" disabled={off} onChange={set('critical')} />
          </div>
        </Panel>

        <Panel title="Trọng số theo nhóm quy tắc">
          <div style={column}>
            <PointField label="Giám sát giao dịch" value={val('TM', weights.TM)} unit="×" step="0.1" disabled={off} onChange={set('TM')} />
            <PointField label="Phát hiện gian lận" value={val('FRD', weights.FRD)} unit="×" step="0.1" disabled={off} onChange={set('FRD')} />
            <PointField label="Khớp danh sách theo dõi" value={val('WL', weights.WL)} unit="×" step="0.1" disabled={off} onChange={set('WL')} />
          </div>
        </Panel>
      </div>

      {canEdit && dirtyGroups.length > 0 && (
        <InlineAlert
          tone="warning"
          icon="file-pen"
          title="Có thay đổi chưa lưu"
          actions={
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
              <Input
                placeholder="Lý do thay đổi (bắt buộc)"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                style={{ width: 260 }}
              />
              <Button size="sm" variant="ghost" disabled={busy} onClick={() => { setDraft({}); setReason(''); setError(''); }}>
                Huỷ
              </Button>
              <Button size="sm" variant="primary" icon="check" disabled={busy} onClick={save}>
                Lưu thay đổi
              </Button>
            </div>
          }
        >
          {error && <span style={{ display: 'block', color: 'var(--risk-crit-fg)' }}>{error}</span>}
        </InlineAlert>
      )}
    </div>
  );
}

