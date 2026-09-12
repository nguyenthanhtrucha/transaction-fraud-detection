// Who may act on a case — mirrors the backend rules so the workspace only offers
// actions the API will accept:
//   - the Analyst who opened the case runs the investigation (start, conclude,
//     evidence, STR/SAR); other Analysts only read it;
//   - one STR/SAR at a time: a new report only when every earlier one is approved;
//   - a Compliance Officer other than the opener approves the conclusion;
//   - Administrator is read-only on cases.
const NO_REPORT_CONCLUSIONS = ['FALSE_POSITIVE', 'INCONCLUSIVE'];

export function casePermissions(kase, reports, { roleCode, userId, readOnly = false } = {}) {
  const isOpener = Boolean(userId) && kase.opened_by === userId;
  const owner = !readOnly && roleCode === 'ANALYST' && isOpener;
  const compliance = !readOnly && roleCode === 'COMPLIANCE_OFFICER';
  const openReport = (reports || []).some((r) => r.status !== 'APPROVED');
  return {
    isOpener,
    canStartInvestigation: owner && kase.status === 'OPEN',
    canConclude: owner && kase.status === 'INVESTIGATING',
    canUploadEvidence: owner && kase.status === 'INVESTIGATING',
    canCreateReport:
      owner && kase.status !== 'OPEN' && !NO_REPORT_CONCLUSIONS.includes(kase.conclusion || '') && !openReport,
    canApproveCase: compliance && !isOpener && kase.status === 'PENDING_APPROVAL',
  };
}

