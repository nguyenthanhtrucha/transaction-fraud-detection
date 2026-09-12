// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function VersionBadge({
  version,
  evaluated,
  current,
  size = 'sm',
  onClick,
  style
}) {
  const shown = version || evaluated || '';
  const label = 'v' + String(shown).replace(/^v/i, '');
  const stale = evaluated && current && String(evaluated) !== String(current);
  const sm = size === 'sm';
  const title = stale ? 'Cảnh báo được đánh giá bằng ' + label + '. Cấu hình hiện tại là v' + String(current).replace(/^v/i, '') + '.' : undefined;
  const El = onClick ? 'button' : 'span';
  return /*#__PURE__*/React.createElement(El, {
    type: onClick ? 'button' : undefined,
    onClick: onClick,
    title: title,
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 4,
      height: sm ? 18 : 22,
      padding: sm ? '0 6px' : '0 8px',
      borderRadius: 'var(--radius-sm)',
      background: 'var(--purple-bg)',
      color: 'var(--purple-fg)',
      border: 'var(--border-width) solid var(--purple-bd)',
      cursor: onClick ? 'pointer' : 'default',
      font: 'var(--fw-medium) ' + (sm ? 'var(--text-2xs)' : 'var(--text-xs)') + '/1 var(--font-mono)',
      whiteSpace: 'nowrap',
      ...style
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "git-commit-horizontal",
    size: sm ? 11 : 12
  }), label, stale ? /*#__PURE__*/React.createElement(Icon, {
    name: "history",
    size: sm ? 11 : 12
  }) : null);
}

export { VersionBadge };

