import { describe, expect, it } from 'vitest';
import { summaryFor } from './summary.js';

const values = (tiles) => tiles.map((t) => t.value);

describe('summaryFor', () => {
  it('builds the alert strip from the live dashboard payload', () => {
    const dash = { alerts: { open_count: 7, open_by_severity: { HIGH: 2, CRITICAL: 1, LOW: 4 }, unassigned_count: 3, escalated_count: 1 } };
    const tiles = summaryFor('alerts', 25, { dash });
    expect(values(tiles)).toEqual(['7', '3', '3', '1', '25']);
    expect(tiles.every((t) => 'unit' in t && 'caption' in t && 'tone' in t)).toBe(true);
  });

  it('shows placeholders when data is missing', () => {
    expect(values(summaryFor('health', 25, {}))).toEqual(['—', '—', '—', '—']);
    expect(summaryFor('unknown', 25, {})).toEqual([]);
  });

  it('reports queue health for Administrator', () => {
    const queue = { redis_connected: true, worker_seen_in_last_300_seconds: false, jobs: { DEAD: 2, READY: 1, QUEUED: 1, RUNNING: 0 } };
    expect(values(summaryFor('health', 25, { queue }))).toEqual(['Đang chạy', 'Không chạy', '2', '2']);
  });

  it('reads the risk bands from system configuration', () => {
    const tiles = summaryFor('threshold', 30, { riskLevels: { medium: 20, high: 45, critical: 75 } });
    expect(values(tiles)).toEqual(['30', '75', '45', '20']);
  });
});

