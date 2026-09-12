// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Dialog } from '../feedback/Dialog';
import { Button } from '../forms/Button';
import { Checkbox } from '../forms/Checkbox';
import { Select } from '../forms/Select';
import { Textarea } from '../forms/Textarea';

function ChangeReasonDialog({
  open,
  title,
  description,
  reasons = [],
  reason,
  note,
  tone = 'warning',
  icon = 'file-pen',
  confirmLabel = 'Lưu thay đổi',
  cancelLabel = 'Huỷ',
  acknowledgement,
  acknowledged,
  diff = [],
  versionNote,
  onReasonChange,
  onNoteChange,
  onAcknowledgeChange,
  onConfirm,
  onClose
}) {
  const blocked = !reason || acknowledgement && !acknowledged;
  return /*#__PURE__*/React.createElement(Dialog, {
    open: open,
    tone: tone,
    icon: icon,
    title: title,
    description: description,
    onClose: onClose,
    width: 520,
    footer: /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement(Button, {
      variant: "ghost",
      onClick: onClose
    }, cancelLabel), /*#__PURE__*/React.createElement(Button, {
      variant: tone === 'danger' ? 'danger' : 'primary',
      disabled: blocked,
      onClick: onConfirm
    }, confirmLabel))
  }, diff.length ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 4,
      padding: 'var(--space-5)',
      background: 'var(--n-25)',
      border: 'var(--border-width) solid var(--border-subtle)',
      borderRadius: 'var(--radius-sm)'
    }
  }, diff.map((d, i) => /*#__PURE__*/React.createElement("div", {
    key: i,
    style: {
      display: 'grid',
      gridTemplateColumns: 'minmax(0,1fr) auto auto auto',
      alignItems: 'center',
      gap: 8
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-mono)',
      color: 'var(--text-muted)'
    }
  }, d.field), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-mono)',
      color: 'var(--text-secondary)',
      textDecoration: 'line-through'
    }
  }, d.from), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-faint)'
    }
  }, "\u2192"), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-semibold) var(--text-xs)/1.4 var(--font-mono)',
      color: 'var(--text-primary)'
    }
  }, d.to)))) : null, /*#__PURE__*/React.createElement(Select, {
    label: "L\xFD do thay \u0111\u1ED5i (b\u1EAFt bu\u1ED9c)",
    options: [{
      value: '',
      label: '— Chọn lý do —'
    }].concat(reasons.map(r => ({
      value: r,
      label: r
    }))),
    value: reason || '',
    onChange: onReasonChange
  }), /*#__PURE__*/React.createElement(Textarea, {
    label: "Ghi ch\xFA",
    rows: 2,
    value: note || '',
    onChange: onNoteChange,
    placeholder: "B\u1ED1i c\u1EA3nh d\xE0nh cho ng\u01B0\u1EDDi ki\u1EC3m tra v\u1EC1 sau"
  }), acknowledgement ? /*#__PURE__*/React.createElement(Checkbox, {
    checked: acknowledged,
    onChange: onAcknowledgeChange,
    label: acknowledgement
  }) : null, versionNote === null ? null : /*#__PURE__*/React.createElement("span", {
    // versionNote={null} hides the note entirely (e.g. business actions on alerts).
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.5 var(--font-sans)',
      color: 'var(--text-muted)',
      textWrap: 'pretty'
    }
  }, versionNote || 'Thay đổi này tạo một phiên bản mới và được ghi vào dấu vết kiểm toán. Các cảnh báo hiện có vẫn giữ phiên bản cấu hình đã dùng khi đánh giá.'));
}

export { ChangeReasonDialog };

