// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';

function initials(name) {
  const parts = String(name || '?').split(/[\s.]+/).filter(Boolean).slice(0, 2);
  return parts.map(s => s[0]).join('').toUpperCase();
}
function Avatar({
  name
}) {
  return /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      justifyContent: 'center',
      flex: '0 0 auto',
      width: 22,
      height: 22,
      borderRadius: 'var(--radius-control)',
      background: name ? 'var(--accent)' : 'var(--n-150)',
      color: name ? 'var(--accent-fg)' : 'var(--text-faint)',
      font: 'var(--fw-semibold) 10px/1 var(--font-sans)'
    }
  }, name ? initials(name) : '—');
}
function AssigneePicker({
  value,
  options = [],
  onChange,
  label,
  unassignedLabel = 'Chưa giao',
  disabled,
  disabledReason,
  style
}) {
  const [open, setOpen] = React.useState(false);
  const ref = React.useRef(null);
  React.useEffect(() => {
    if (!open) return;
    const onDoc = e => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    return () => document.removeEventListener('mousedown', onDoc);
  }, [open]);
  const current = options.find(o => o.id === value);
  return /*#__PURE__*/React.createElement("div", {
    ref: ref,
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 5,
      position: 'relative',
      ...style
    }
  }, label ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-medium) var(--text-xs)/1.2 var(--font-sans)',
      color: 'var(--text-secondary)'
    }
  }, label) : null, /*#__PURE__*/React.createElement("button", {
    type: "button",
    disabled: disabled,
    title: disabled ? disabledReason : undefined,
    onClick: () => setOpen(o => !o),
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 8,
      height: 'var(--control-height)',
      padding: '0 8px',
      background: 'var(--surface-card)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-control)',
      cursor: disabled ? 'not-allowed' : 'pointer',
      opacity: disabled ? .55 : 1,
      font: 'var(--type-body-sm)',
      color: 'var(--text-primary)',
      transition: 'var(--transition-control)'
    }
  }, /*#__PURE__*/React.createElement(Avatar, {
    name: current ? current.name : null
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      flex: 1,
      textAlign: 'left',
      overflow: 'hidden',
      textOverflow: 'ellipsis',
      whiteSpace: 'nowrap',
      color: current ? 'var(--text-primary)' : 'var(--text-muted)'
    }
  }, current ? current.name : unassignedLabel), /*#__PURE__*/React.createElement(Icon, {
    name: "chevron-down",
    size: 14,
    color: "var(--text-faint)"
  })), open ? /*#__PURE__*/React.createElement("div", {
    role: "listbox",
    style: {
      position: 'absolute',
      top: '100%',
      left: 0,
      right: 0,
      marginTop: 4,
      zIndex: 30,
      padding: 4,
      background: 'var(--surface-raised)',
      border: 'var(--border-width) solid var(--border-default)',
      borderRadius: 'var(--radius-md)',
      boxShadow: 'var(--shadow-2)',
      maxHeight: 240,
      overflowY: 'auto'
    }
  }, options.map(o => /*#__PURE__*/React.createElement("button", {
    key: o.id,
    role: "option",
    "aria-selected": o.id === value,
    type: "button",
    onClick: () => {
      setOpen(false);
      if (onChange) onChange(o.id, o);
    },
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 8,
      width: '100%',
      minHeight: 34,
      padding: '4px 8px',
      border: 'none',
      borderRadius: 'var(--radius-control)',
      textAlign: 'left',
      cursor: 'pointer',
      background: o.id === value ? 'var(--surface-selected)' : 'transparent'
    }
  }, /*#__PURE__*/React.createElement(Avatar, {
    name: o.name
  }), /*#__PURE__*/React.createElement("span", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      minWidth: 0
    }
  }, /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--type-body-sm)',
      color: 'var(--text-primary)'
    }
  }, o.name), o.role || o.workload != null ? /*#__PURE__*/React.createElement("span", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.3 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, o.role || '', o.workload != null ? (o.role ? ' · ' : '') + o.workload + ' việc đang mở' : '') : null)))) : null);
}

export { AssigneePicker };

