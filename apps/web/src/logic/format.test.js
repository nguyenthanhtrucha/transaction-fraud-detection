import { describe, expect, it } from 'vitest';
import { fmtDate, fmtDateTime, fmtMoney, fmtScore, fmtSize, pct, riskKey } from './format.js';

describe('format helpers', () => {
  it('formats sizes', () => {
    expect(fmtSize(null)).toBe('—');
    expect(fmtSize(512)).toBe('512 B');
    expect(fmtSize(2048)).toBe('2 KB');
    expect(fmtSize(5 * 1024 * 1024)).toBe('5.0 MB');
  });

  it('prints absolute UTC timestamps', () => {
    expect(fmtDateTime('2026-09-08T05:32:10Z')).toBe('2026-09-08 05:32 UTC');
    expect(fmtDate('2026-09-08T23:59:00Z')).toBe('2026-09-08');
    expect(fmtDateTime(null)).toBe('—');
    expect(fmtDateTime('không phải ngày')).toBe('không phải ngày');
  });

  it('formats money the Vietnamese way', () => {
    expect(fmtMoney('48200000.00', 'VND')).toBe('48.200.000 VND');
    expect(fmtMoney(1234.5, 'USD')).toBe('1.234,50 USD');
    expect(fmtMoney(null, 'VND')).toBe('—');
    expect(fmtMoney('abc', 'VND')).toBe('abc VND');
  });

  it('normalises scores, risk keys and percentages', () => {
    expect(fmtScore('54.567')).toBe(54.57);
    expect(fmtScore('x')).toBeNull();
    expect(riskKey('HIGH')).toBe('high');
    expect(riskKey(null)).toBe('low');
    expect(pct(0.254)).toBe('25%');
    expect(pct(null)).toBe('—');
  });
});

