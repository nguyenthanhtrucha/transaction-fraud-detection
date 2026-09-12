import { describe, expect, it } from 'vitest';
import {
  alertRow, approvalRowFromCase, auditActionLabel, regulatoryText, ruleRow, userRow, watchlistRow,
} from './adapters.js';

describe('backend → screen adapters', () => {
  it('shapes an alert row with business codes and Vietnamese labels', () => {
    const row = alertRow({
      alert_id: 'a1', alert_code: 'ALT-260912-000001', risk_level: 'CRITICAL', risk_score: '94.614',
      amount: '79640000.00', currency: 'VND', transaction_type: 'TRANSFER', matched_rule_count: 3,
      status: 'OPEN', created_at: '2026-09-12T08:33:10Z', assigned_to: null,
    });
    expect(row).toMatchObject({
      id: 'a1', code: 'ALT-260912-000001', level: 'critical', score: 94.61, amount: '79.640.000 VND',
      type: 'Chuyển khoản', rules: 3, assignee: '—', created: '2026-09-12 08:33 UTC',
    });
  });

  it('never shows a UUID in place of a missing business code', () => {
    expect(alertRow({ alert_id: '0190e4b0-uuid' }).code).toBe('—');
  });

  it('labels regulatory flags and audit actions', () => {
    expect(regulatoryText([])).toBe('Không');
    expect(regulatoryText(['LVTR_CASH', 'OTHER'])).toBe('Báo cáo tiền mặt giá trị lớn · OTHER');
    expect(auditActionLabel('UPDATE_CONFIG')).toBe('Cập nhật cấu hình hệ thống');
    expect(auditActionLabel('SOMETHING_NEW')).toBe('SOMETHING_NEW');
  });

  it('shapes admin rows', () => {
    expect(ruleRow({ rule_code: 'TM-01', version: 3, is_active: true, precision: 0.1234 })).toMatchObject({
      id: 'TM-01', version: 'v3', status: 'ACTIVE', precision: '12.3%',
    });
    expect(ruleRow({ rule_code: 'TM-02', version: 1, is_active: false }).precision).toBe('—');
    expect(watchlistRow({ watchlist_id: 'w', entity_type: 'DEVICE', is_active: false, source: 'SBV' })).toMatchObject({
      type: 'Thiết bị', status: 'DISABLED', sourceLabel: 'Ngân hàng Nhà nước',
    });
    expect(userRow({ user_id: 'u', is_active: true, last_login: null }).lastLogin).toBe('—');
  });

  it('describes a case waiting for approval', () => {
    expect(approvalRowFromCase({ case_id: 'c', conclusion: 'CONFIRMED_FRAUD' }).outcome).toBe('Đề xuất: Xác nhận gian lận');
    expect(approvalRowFromCase({ case_id: 'c' }).outcome).toBe('Chờ kết luận điều tra');
  });
});

