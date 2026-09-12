// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function Pagination({
  page = 1,
  pageSize = 50,
  total = 0,
  pageSizeOptions = [25, 50, 100],
  hideSummary = false,
  onPageChange,
  onPageSizeChange,
  style
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);
  const fmt = n => n.toLocaleString('vi-VN');
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      gap: 'var(--space-5)',
      flexWrap: 'wrap',
      ...style
    }
  }, hideSummary ? null : /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      fontFamily: 'var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)'
    }
  }, fmt(from), "\u2013", fmt(to)), " trong ", /*#__PURE__*/React.createElement("span", {
    style: {
      fontFamily: 'var(--font-mono)',
      fontVariantNumeric: 'tabular-nums'
    }
  }, fmt(total)), " b\u1EA3n ghi \xB7 ph\xE2n trang ph\xEDa server"), /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 8
    }
  }, onPageSizeChange ? /*#__PURE__*/React.createElement("label", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, "S\u1ED1 d\xF2ng", /*#__PURE__*/React.createElement("select", {
    value: pageSize,
    onChange: e => onPageSizeChange && onPageSizeChange(Number(e.target.value)),
    style: {
      height: 26,
      padding: '0 6px',
      font: 'var(--fw-regular) var(--text-xs)/1 var(--font-mono)',
      color: 'var(--text-primary)',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-sm)',
      cursor: 'pointer'
    }
  }, pageSizeOptions.map(o => /*#__PURE__*/React.createElement("option", {
    key: o,
    value: o
  }, o)))) : null, /*#__PURE__*/React.createElement(PageBtn, {
    icon: "chevron-left",
    label: "Trang tr\u01B0\u1EDBc",
    disabled: page <= 1,
    onClick: () => onPageChange && onPageChange(page - 1)
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-mono)',
      fontVariantNumeric: 'tabular-nums',
      color: 'var(--text-primary)',
      minWidth: 62,
      textAlign: 'center'
    }
  }, page, " / ", pages), /*#__PURE__*/React.createElement(PageBtn, {
    icon: "chevron-right",
    label: "Trang sau",
    disabled: page >= pages,
    onClick: () => onPageChange && onPageChange(page + 1)
  })));
}
function PageBtn({
  icon,
  label,
  disabled,
  onClick
}) {
  return /*#__PURE__*/React.createElement("button", {
    type: "button",
    "aria-label": label,
    title: label,
    disabled: disabled,
    onClick: onClick,
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'center',
      width: 26,
      height: 26,
      borderRadius: 'var(--radius-sm)',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-default)',
      color: 'var(--text-secondary)',
      cursor: disabled ? 'not-allowed' : 'pointer',
      opacity: disabled ? .4 : 1,
      transition: 'var(--transition-control)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: icon,
    size: 14
  }));
}

export { Pagination };

