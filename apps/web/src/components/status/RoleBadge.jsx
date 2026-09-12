// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

// Role KHÔNG dùng lại mapping màu của risk (§16, §26).
const ROLES = {
  ANALYST: ['Analyst', 'var(--role-analyst-fg)', 'var(--role-analyst-bg)', 'var(--role-analyst-bd)', 'user-search'],
  COMPLIANCE_OFFICER: ['Compliance Officer', 'var(--role-officer-fg)', 'var(--role-officer-bg)', 'var(--role-officer-bd)', 'user-check'],
  ADMINISTRATOR: ['Administrator', 'var(--role-admin-fg)', 'var(--role-admin-bg)', 'var(--role-admin-bd)', 'shield'],
  ADMIN: ['Administrator', 'var(--role-admin-fg)', 'var(--role-admin-bg)', 'var(--role-admin-bd)', 'shield']
};
function RoleBadge({
  role,
  size = 'md',
  showIcon = true,
  readOnly,
  style
}) {
  const key = String(role || '').trim().toUpperCase().replace(/[\s-]+/g, '_');
  const entry = ROLES[key] || ROLES.ANALYST;
  const sm = size === 'sm';
  return /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      ...style
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 4,
      height: sm ? 18 : 22,
      padding: sm ? '0 6px' : '0 8px',
      borderRadius: 'var(--radius-sm)',
      background: entry[2],
      color: entry[1],
      border: 'var(--border-width) solid ' + entry[3],
      font: 'var(--fw-semibold) ' + (sm ? 'var(--text-2xs)' : 'var(--text-xs)') + '/1 var(--font-sans)',
      whiteSpace: 'nowrap'
    }
  }, showIcon ? /*#__PURE__*/React.createElement(Icon, {
    name: entry[4],
    size: sm ? 11 : 12,
    strokeWidth: 2
  }) : null, entry[0]), readOnly ? /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 3,
      height: sm ? 18 : 22,
      padding: '0 6px',
      borderRadius: 'var(--radius-sm)',
      background: 'var(--n-100)',
      color: 'var(--text-muted)',
      border: 'var(--border-width) solid var(--border-default)',
      font: 'var(--fw-medium) var(--text-2xs)/1 var(--font-sans)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "eye",
    size: 11
  }), "Chỉ đọc") : null);
}

export { RoleBadge };

