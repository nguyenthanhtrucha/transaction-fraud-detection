import { describe, expect, it } from 'vitest';
import { casePermissions } from './casePermissions.js';

const kase = (over = {}) => ({ opened_by: 'owner', status: 'OPEN', conclusion: null, ...over });
const analyst = (userId = 'owner') => ({ roleCode: 'ANALYST', userId });

describe('casePermissions', () => {
  it('lets only the opening Analyst start and run the investigation', () => {
    expect(casePermissions(kase(), [], analyst()).canStartInvestigation).toBe(true);
    const other = casePermissions(kase({ status: 'INVESTIGATING' }), [], analyst('someone-else'));
    expect(other).toMatchObject({
      isOpener: false, canStartInvestigation: false, canConclude: false, canUploadEvidence: false, canCreateReport: false,
    });
    const owner = casePermissions(kase({ status: 'INVESTIGATING' }), [], analyst());
    expect(owner).toMatchObject({ canConclude: true, canUploadEvidence: true, canCreateReport: true });
  });

  it('allows one open STR/SAR per case', () => {
    const investigating = kase({ status: 'INVESTIGATING' });
    expect(casePermissions(investigating, [{ status: 'DRAFT' }], analyst()).canCreateReport).toBe(false);
    expect(casePermissions(investigating, [{ status: 'SUBMITTED' }], analyst()).canCreateReport).toBe(false);
    expect(casePermissions(investigating, [{ status: 'APPROVED' }], analyst()).canCreateReport).toBe(true);
  });

  it('refuses STR/SAR for an open case or a no-report conclusion', () => {
    expect(casePermissions(kase(), [], analyst()).canCreateReport).toBe(false);
    const falsePositive = kase({ status: 'PENDING_APPROVAL', conclusion: 'FALSE_POSITIVE' });
    expect(casePermissions(falsePositive, [], analyst()).canCreateReport).toBe(false);
  });

  it('lets a Compliance Officer other than the opener approve', () => {
    const pending = kase({ status: 'PENDING_APPROVAL', conclusion: 'CONFIRMED_AML' });
    expect(casePermissions(pending, [], { roleCode: 'COMPLIANCE_OFFICER', userId: 'co' }).canApproveCase).toBe(true);
    expect(casePermissions(pending, [], { roleCode: 'COMPLIANCE_OFFICER', userId: 'owner' }).canApproveCase).toBe(false);
    expect(casePermissions(pending, [], analyst()).canApproveCase).toBe(false);
  });

  it('gives a read-only Administrator no actions', () => {
    const perms = casePermissions(kase({ opened_by: 'admin' }), [], { roleCode: 'ANALYST', userId: 'admin', readOnly: true });
    expect(Object.entries(perms).filter(([key, value]) => key !== 'isOpener' && value)).toEqual([]);
  });
});

