// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';
import { Badge } from '../status/Badge';

const INTEGRITY = {
  verified: ['Toàn vẹn đã xác minh', 'var(--ok-fg)', 'var(--ok-bg)', 'var(--ok-bd)', 'shield-check'],
  pending: ['Chờ xác minh', 'var(--warn-fg)', 'var(--warn-bg)', 'var(--warn-bd)', 'clock'],
  failed: ['Xác minh thất bại', 'var(--danger-fg)', 'var(--danger-bg)', 'var(--danger-bd)', 'shield-x']
};
function EvidenceCard({
  name,
  kind,
  size,
  uploadedBy,
  uploadedAt,
  hash,
  integrity = 'verified',
  canDownload = true,
  canPreview,
  restrictedReason,
  onDownload,
  style
}) {
  const st = INTEGRITY[integrity] || INTEGRITY.verified;
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 8,
      padding: 'var(--space-5)',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-subtle)',
      borderRadius: 'var(--radius-panel)',
      ...style
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'flex-start',
      gap: 8,
      minWidth: 0
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'center',
      width: 26,
      height: 26,
      flex: '0 0 auto',
      borderRadius: 'var(--radius-sm)',
      background: 'var(--surface-sunken)',
      color: 'var(--text-secondary)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "paperclip",
    size: 14
  })), /*#__PURE__*/React.createElement("div", {
    style: {
      minWidth: 0,
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      gap: 3
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-sm)/1.35 var(--font-mono)',
      color: 'var(--text-primary)',
      overflowWrap: 'anywhere'
    }
  }, name), /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      flexWrap: 'wrap'
    }
  }, kind ? /*#__PURE__*/React.createElement(Badge, {
    size: "sm"
  }, kind) : null, size ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.3 var(--font-mono)',
      color: 'var(--text-muted)'
    }
  }, size) : null)), /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 4,
      height: 20,
      padding: '0 6px',
      flex: '0 0 auto',
      borderRadius: 'var(--radius-sm)',
      background: st[2],
      color: st[1],
      border: 'var(--border-width) solid ' + st[3],
      font: 'var(--fw-medium) var(--text-2xs)/1 var(--font-sans)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: st[4],
    size: 11,
    strokeWidth: 2
  }), st[0])), /*#__PURE__*/React.createElement("dl", {
    style: {
      margin: 0,
      display: 'grid',
      gridTemplateColumns: '96px minmax(0,1fr)',
      rowGap: 4,
      columnGap: 10
    }
  }, /*#__PURE__*/React.createElement("dt", {
    style: dt
  }, "Ng\u01B0\u1EDDi t\u1EA3i l\xEAn"), /*#__PURE__*/React.createElement("dd", {
    style: dd
  }, uploadedBy), /*#__PURE__*/React.createElement("dt", {
    style: dt
  }, "Th\u1EDDi \u0111i\u1EC3m"), /*#__PURE__*/React.createElement("dd", {
    style: {
      ...dd,
      fontFamily: 'var(--font-mono)'
    }
  }, uploadedAt), hash ? /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("dt", {
    style: dt
  }, "SHA-256"), /*#__PURE__*/React.createElement("dd", {
    style: {
      ...dd,
      fontFamily: 'var(--font-mono)',
      overflowWrap: 'anywhere',
      color: 'var(--text-secondary)'
    }
  }, hash)) : null), /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 8
    }
  }, /*#__PURE__*/React.createElement("button", {
    type: "button",
    disabled: !canDownload,
    title: !canDownload ? restrictedReason : undefined,
    onClick: onDownload,
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      height: 'var(--control-height-sm)',
      padding: '0 10px',
      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-primary)',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-sm)',
      cursor: canDownload ? 'pointer' : 'not-allowed',
      opacity: canDownload ? 1 : .45
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: "download",
    size: 13
  }), "T\u1EA3i xu\u1ED1ng"), !canPreview ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, restrictedReason || 'Không hiển thị xem trước với loại tệp nhạy cảm.') : null));
}
const dt = {
  font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
  color: 'var(--text-muted)'
};
const dd = {
  margin: 0,
  font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
  color: 'var(--text-primary)'
};

export { EvidenceCard };

