import { describe, expect, it } from 'vitest';
import { pageActions } from './pageActions.js';

const actionsFor = (alert, roleCode = 'ANALYST', userId = 'u1') =>
  pageActions({ kind: 'alertDetail' }, roleCode, false, { alert, userId }).map((a) => a.action);

describe('alert detail actions follow the lifecycle', () => {
  it('lets only an Analyst claim an open alert', () => {
    expect(actionsFor({ status: 'OPEN' })).toEqual(['take-alert']);
    expect(actionsFor({ status: 'OPEN' }, 'COMPLIANCE_OFFICER')).toEqual([]);
    expect(actionsFor({ status: 'OPEN' }, 'ADMIN')).toEqual([]);
  });

  it('offers dismiss and open-case only to the assigned Analyst', () => {
    expect(actionsFor({ status: 'IN_REVIEW', assigned_to: 'u1' })).toEqual(['dismiss-alert', 'create-case-from-alert']);
    expect(actionsFor({ status: 'IN_REVIEW', assigned_to: 'u2' })).toEqual([]);
    expect(actionsFor({ status: 'IN_REVIEW', assigned_to: 'u1' }, 'COMPLIANCE_OFFICER')).toEqual([]);
  });

  it('links escalated or closed alerts to their case', () => {
    expect(actionsFor({ status: 'ESCALATED', case_id: 'c1' }, 'COMPLIANCE_OFFICER')).toEqual(['open-case']);
    expect(actionsFor({ status: 'CLOSED', case_id: 'c1' })).toEqual(['open-case']);
    expect(actionsFor({ status: 'CLOSED', case_id: null })).toEqual([]);
    expect(actionsFor({ status: 'DISMISSED' })).toEqual([]);
  });

  it('shows nothing until the alert is loaded', () => {
    expect(actionsFor(null)).toEqual([]);
  });
});

describe('list screen actions', () => {
  it('offers create on creatable lists', () => {
    expect(pageActions({ kind: 'list', list: 'watchlist' }, 'ADMIN', false).map((a) => a.action)).toEqual(['create']);
  });

  it('has no refresh button on live lists', () => {
    expect(pageActions({ kind: 'list', list: 'queue' }, 'ANALYST', false)).toEqual([]);
    expect(pageActions({ kind: 'list', list: 'audit' }, 'ADMIN', false).map((a) => a.action)).toEqual(['refresh']);
  });

  it('gives Administrator no business actions on read-only screens', () => {
    expect(pageActions({ kind: 'list', list: 'cases' }, 'ADMIN', true)).toEqual([]);
  });
});

