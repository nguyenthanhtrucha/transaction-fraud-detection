// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function MenuButton({
  label,
  icon = 'ellipsis',
  items = [],
  size = 'sm',
  variant = 'secondary',
  align = 'right',
  onSelect,
  style
}) {
  const [open, setOpen] = React.useState(false);
  const ref = React.useRef(null);
  React.useEffect(() => {
    if (!open) return;
    const onDoc = e => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    };
    const onKey = e => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    window.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDoc);
      window.removeEventListener('keydown', onKey);
    };
  }, [open]);
  const h = size === 'sm' ? 'var(--control-height-sm)' : 'var(--control-height)';
  const menuPos = align === 'left' ? {
    left: 0
  } : {
    right: 0
  };
  return /*#__PURE__*/React.createElement("div", {
    ref: ref,
    style: {
      position: 'relative',
      display: 'inline-flex',
      ...style
    }
  }, /*#__PURE__*/React.createElement("button", {
    type: "button",
    "aria-haspopup": "menu",
    "aria-expanded": open,
    "aria-label": label || 'Hành động khác',
    onClick: () => setOpen(o => !o),
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 6,
      height: h,
      padding: label ? '0 10px' : '0 7px',
      font: 'var(--fw-medium) var(--text-xs)/1 var(--font-sans)',
      color: 'var(--text-primary)',
      background: variant === 'ghost' ? 'transparent' : 'var(--surface-card)',
      border: 'var(--border-width) solid ' + (variant === 'ghost' ? 'transparent' : 'var(--border-default)'),
      borderRadius: 'var(--radius-control)',
      cursor: 'pointer',
      transition: 'var(--transition-control)'
    }
  }, label, /*#__PURE__*/React.createElement(Icon, {
    name: icon,
    size: 14,
    color: "var(--text-secondary)"
  })), open ? /*#__PURE__*/React.createElement("div", {
    role: "menu",
    style: {
      position: 'absolute',
      top: 'calc(100% + 4px)',
      zIndex: 30,
      minWidth: 210,
      padding: 4,
      background: 'var(--surface-raised)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-md)',
      boxShadow: 'var(--shadow-2)',
      ...menuPos
    }
  }, items.map((it, i) => it.separator ? /*#__PURE__*/React.createElement("div", {
    key: 's' + i,
    style: {
      height: 1,
      background: 'var(--border-subtle)',
      margin: '4px 0'
    }
  }) : /*#__PURE__*/React.createElement("button", {
    key: it.id || i,
    role: "menuitem",
    type: "button",
    disabled: it.disabled,
    title: it.disabled ? it.disabledReason : undefined,
    onClick: () => {
      setOpen(false);
      if (onSelect) onSelect(it);
      if (it.onSelect) it.onSelect();
    },
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 8,
      width: '100%',
      minHeight: 30,
      padding: '0 8px',
      border: 'none',
      borderRadius: 'var(--radius-control)',
      background: 'transparent',
      textAlign: 'left',
      cursor: it.disabled ? 'not-allowed' : 'pointer',
      opacity: it.disabled ? .45 : 1,
      font: 'var(--fw-regular) var(--text-sm)/1.3 var(--font-sans)',
      color: it.tone === 'danger' ? 'var(--danger-fg)' : 'var(--text-primary)'
    }
  }, it.icon ? /*#__PURE__*/React.createElement(Icon, {
    name: it.icon,
    size: 14
  }) : null, it.label))) : null);
}

export { MenuButton };

