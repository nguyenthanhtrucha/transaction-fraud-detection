// single compact row: a segmented control for the views (with optional counts),
// then search / selects, then right-aligned actions. No "saved filter" label and
// no second row of filter chips — the controls themselves show what is applied.
import React from 'react';

function Segmented({ views, activeView, onViewChange }) {
  return /*#__PURE__*/React.createElement("div", {
    role: "tablist",
    style: {
      display: 'inline-flex',
      alignItems: 'center',
      gap: 4,
      padding: 4,
      flex: '0 0 auto',
      maxWidth: '100%',
      overflowX: 'auto',
      background: 'var(--surface-sunken)',
      borderRadius: 'var(--radius-pill)'
    }
  }, views.map(v => {
    const id = v.id || v.label;
    const on = id === activeView;
    // Vừa khít nội dung, cao hơn và bo tròn dạng viên thuốc.
    return /*#__PURE__*/React.createElement("button", {
      key: id,
      type: "button",
      role: "tab",
      "aria-selected": on,
      onClick: () => onViewChange && onViewChange(id),
      style: {
        display: 'inline-flex',
        alignItems: 'center',
        gap: 6,
        height: 34,
        padding: '0 14px',
        cursor: 'pointer',
        whiteSpace: 'nowrap',
        border: 'none',
        borderRadius: 'var(--radius-pill)',
        background: on ? 'var(--surface-card)' : 'transparent',
        boxShadow: on ? 'var(--shadow-1), 0 0 0 1px var(--border-subtle)' : 'none',
        color: on ? 'var(--text-primary)' : 'var(--text-secondary)',
        font: (on ? 'var(--fw-semibold)' : 'var(--fw-medium)') + ' var(--text-xs)/1 var(--font-sans)',
        transition: 'var(--transition-control)'
      }
    }, v.label, v.count != null ? /*#__PURE__*/React.createElement("span", {
      style: {
        minWidth: 18,
        padding: '2px 5px',
        borderRadius: 'var(--radius-pill)',
        background: on ? 'var(--accent-subtle)' : 'transparent',
        color: on ? 'var(--brand-fg)' : 'var(--text-faint)',
        font: 'var(--fw-medium) 11px/1 var(--font-mono)',
        fontVariantNumeric: 'tabular-nums',
        textAlign: 'center'
      }
    }, v.count) : null);
  }));
}

function FilterBar({
  children,
  views = [],
  activeView,
  onViewChange,
  right,
  sticky,
  style
}) {
  return /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flexWrap: 'wrap',
      position: sticky ? 'sticky' : 'static',
      top: 0,
      zIndex: 4,
      ...style
    }
  }, views.length > 1 ? /*#__PURE__*/React.createElement(Segmented, {
    views,
    activeView,
    onViewChange
  }) : null, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flexWrap: 'wrap',
      flex: '1 1 320px',
      minWidth: 0
    }
  }, children), right ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flex: '0 0 auto',
      marginLeft: 'auto'
    }
  }, right) : null);
}

export { FilterBar };

