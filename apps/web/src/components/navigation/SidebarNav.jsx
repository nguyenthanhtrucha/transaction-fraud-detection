// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function SidebarNav({
  sections = [],
  activeId,
  onSelect,
  logoSrc,
  logoHeight,
  footer,
  collapsed: controlled,
  collapsible = true,
  style
}) {
  const [internal, setInternal] = React.useState(false);
  const collapsed = controlled != null ? controlled : internal;
  return /*#__PURE__*/React.createElement("nav", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      width: collapsed ? 'var(--sidebar-width-collapsed)' : 'var(--sidebar-width)',
      flex: '0 0 auto',
      height: '100%',
      background: 'transparent',
      border: 'none',
      overflow: 'hidden',
      transition: 'width var(--dur-base) var(--ease-standard)',
      ...style
    }
  }, logoSrc ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      height: 'var(--header-height)',
      padding: collapsed ? '0 10px' : '0 var(--space-6)',
      flex: '0 0 auto'
    }
  }, /*#__PURE__*/React.createElement("img", {
    src: collapsed ? logoSrc.replace('logo-inverse', 'logo-mark-inverse') : logoSrc,
    alt: "hệ thống giám sát giao dịch và phát hiện gian lận",
    style: {
      height: collapsed ? 22 : logoHeight || 20,
      width: 'auto'
    }
  })) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      flex: 1,
      overflowY: 'auto',
      padding: 'var(--space-5) var(--space-3)'
    }
  }, sections.map((sec, si) => /*#__PURE__*/React.createElement("div", {
    key: sec.label || si,
    style: {
      marginBottom: 'var(--space-6)'
    }
  }, sec.label ? collapsed ? /*#__PURE__*/React.createElement("div", {
    style: {
      height: 1,
      background: 'var(--chrome-border)',
      margin: '0 8px var(--space-4)'
    }
  }) : /*#__PURE__*/React.createElement("div", {
    style: {
      padding: '2px 9px 8px',
      font: 'var(--fw-bold) 14px/1.4 var(--font-sans)',
      letterSpacing: '.05em',
      textTransform: 'uppercase',
      color: 'var(--chrome-fg-strong)'
    }
  }, sec.label) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 1
    }
  }, sec.items.map(item => /*#__PURE__*/React.createElement(NavItem, {
    key: item.id,
    item: item,
    active: item.id === activeId,
    collapsed: collapsed,
    onSelect: onSelect
  })))))), footer ? /*#__PURE__*/React.createElement("div", {
    style: {
      flex: '0 0 auto',
      padding: 'var(--space-5)',
      borderTop: 'var(--border-width) solid var(--chrome-border)'
    }
  }, footer) : null, collapsible && controlled == null ? /*#__PURE__*/React.createElement("button", {
    type: "button",
    onClick: () => setInternal(c => !c),
    title: collapsed ? 'Mở rộng điều hướng' : 'Thu gọn điều hướng',
    "aria-label": collapsed ? 'Mở rộng điều hướng' : 'Thu gọn điều hướng',
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 10,
      flex: '0 0 auto',
      minHeight: 36,
      padding: collapsed ? '7px 14px' : '7px 12px',
      border: 'none',
      borderTop: 'var(--border-width) solid var(--chrome-border)',
      background: 'transparent',
      color: 'var(--chrome-fg-dim)',
      cursor: 'pointer',
      font: 'var(--fw-regular) var(--text-xs)/1.3 var(--font-sans)'
    }
  }, /*#__PURE__*/React.createElement(Icon, {
    name: collapsed ? 'chevrons-right' : 'chevrons-left',
    size: 15
  }), collapsed ? null : 'Thu gọn') : null);
}
function NavItem({
  item,
  active,
  collapsed,
  onSelect
}) {
  const [hover, setHover] = React.useState(false);
  return /*#__PURE__*/React.createElement("button", {
    type: "button",
    title: collapsed ? item.label : undefined,
    "aria-label": item.label,
    "aria-current": active ? 'page' : undefined,
    onClick: () => onSelect && onSelect(item.id),
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
    style: {
      position: 'relative',
      display: 'flex',
      alignItems: 'center',
      gap: 10,
      width: '100%',
      // cao hơn + line-height rộng hơn để dấu tiếng Việt (dấu nặng, dấu mũ) không bị cắt
      minHeight: 38,
      padding: collapsed ? '7px 11px' : '7px 12px',
      border: 'none',
      borderRadius: 'var(--radius-lg)',
      cursor: 'pointer',
      textAlign: 'left',
      background: active ? 'var(--chrome-active)' : hover ? 'var(--chrome-hover)' : 'transparent',
      // Active text/icon colours are tokens so dark mode can put dark text on lime.
      color: active ? 'var(--chrome-active-fg)' : 'var(--chrome-fg)',
      font: (active ? 'var(--fw-semibold)' : 'var(--fw-regular)') + ' var(--text-sm)/1.35 var(--font-sans)',
      boxShadow: active ? 'var(--nav-active-glow, none)' : 'none',
      transition: 'var(--transition-control)'
    }
  }, active ? /*#__PURE__*/React.createElement("span", {
    style: {
      position: 'absolute',
      left: 4,
      top: 8,
      bottom: 8,
      width: 2,
      borderRadius: 1,
      background: 'var(--chrome-nav-accent)'
    }
  }) : null, /*#__PURE__*/React.createElement(Icon, {
    name: item.icon,
    size: 16,
    color: active ? 'var(--chrome-active-icon)' : 'var(--chrome-fg-dim)'
  }), collapsed ? null : /*#__PURE__*/React.createElement(React.Fragment, null, /*#__PURE__*/React.createElement("span", {
    style: {
      flex: 1,
      overflow: 'hidden',
      textOverflow: 'ellipsis',
      whiteSpace: 'nowrap'
    }
  }, item.label), item.count ? /*#__PURE__*/React.createElement("span", {
    // Huy hiệu thông báo: vòng tròn đỏ, số trắng; ẩn khi bằng 0, rút gọn "99+".
    "aria-label": item.count + ' mục',
    style: {
      minWidth: 22,
      height: 22,
      padding: '0 6px',
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'center',
      borderRadius: 'var(--radius-pill)',
      fontVariantNumeric: 'tabular-nums',
      font: 'var(--fw-bold) 12px/1 var(--font-sans)',
      background: 'var(--danger-solid)',
      color: '#FFFFFF',
      boxShadow: '0 1px 2px rgba(155,34,38,.35)'
    }
  }, item.count > 99 ? '99+' : item.count) : null));
}

export { SidebarNav };

