// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';
import { Icon } from '../core/Icon';
import { Checkbox } from '../forms/Checkbox';

function DataTable({
  columns = [],
  rows = [],
  rowKey = 'id',
  density = 'default',
  selectable,
  selected = [],
  onSelectionChange,
  sort,
  onSortChange,
  onRowClick,
  activeRowKey,
  emptyState,
  footer,
  // bare: the table sits inside a Panel — no own border / rounding, the panel frames it.
  bare,
  style
}) {
  const h = density === 'compact' ? 'var(--row-height-compact)' : 'var(--row-height)';
  const frame = bare
    ? { border: 'none', borderRadius: 0, background: 'transparent' }
    : { border: 'var(--border-width) solid var(--border-subtle)', borderRadius: 'var(--radius-panel)', background: 'var(--surface-card)' };
  const keyOf = r => typeof rowKey === 'function' ? rowKey(r) : r[rowKey];
  const allOn = selectable && rows.length > 0 && selected.length === rows.length;
  const someOn = selectable && selected.length > 0 && !allOn;
  const toggleAll = () => onSelectionChange && onSelectionChange(allOn ? [] : rows.map(keyOf));
  const toggleRow = k => {
    if (!onSelectionChange) return;
    onSelectionChange(selected.includes(k) ? selected.filter(x => x !== k) : selected.concat([k]));
  };
  const clickSort = col => {
    if (!col.sortable || !onSortChange) return;
    const dir = sort && sort.key === col.key && sort.dir === 'asc' ? 'desc' : 'asc';
    onSortChange({
      key: col.key,
      dir
    });
  };
  return /*#__PURE__*/React.createElement("div", {
    style: {
      ...frame,
      overflow: 'hidden',
      ...style
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      overflowX: 'auto'
    }
  }, /*#__PURE__*/React.createElement("table", {
    style: {
      width: '100%',
      borderCollapse: 'separate',
      borderSpacing: 0,
      font: 'var(--type-table)'
    }
  }, /*#__PURE__*/React.createElement("thead", null, /*#__PURE__*/React.createElement("tr", null, selectable ? /*#__PURE__*/React.createElement("th", {
    style: thStyle(38)
  }, /*#__PURE__*/React.createElement(Checkbox, {
    checked: allOn,
    indeterminate: someOn,
    onChange: toggleAll
  })) : null, columns.map(col => {
    const on = sort && sort.key === col.key;
    return /*#__PURE__*/React.createElement("th", {
      key: col.key,
      style: {
        ...thStyle(col.width),
        textAlign: col.align === 'left' ? 'left' : 'center',
        cursor: col.sortable ? 'pointer' : 'default',
        userSelect: 'none'
      },
      onClick: () => clickSort(col)
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        display: 'inline-flex',
        alignItems: 'center',
        gap: 4,
        justifyContent: col.align === 'right' ? 'flex-end' : 'flex-start',
        color: on ? 'var(--text-primary)' : undefined
      }
    }, col.header, col.sortable ? /*#__PURE__*/React.createElement(Icon, {
      name: on ? sort.dir === 'asc' ? 'arrow-up' : 'arrow-down' : 'chevrons-up-down',
      size: 12,
      color: on ? 'var(--accent)' : 'var(--text-faint)'
    }) : null));
  }))), /*#__PURE__*/React.createElement("tbody", null, rows.length === 0 ? /*#__PURE__*/React.createElement("tr", null, /*#__PURE__*/React.createElement("td", {
    colSpan: columns.length + (selectable ? 1 : 0),
    style: {
      padding: 'var(--space-9)',
      textAlign: 'center'
    }
  }, emptyState)) : rows.map(row => {
    const k = keyOf(row);
    const isActive = activeRowKey != null && k === activeRowKey;
    const isSel = selectable && selected.includes(k);
    return /*#__PURE__*/React.createElement(Row, {
      key: k,
      h: h,
      active: isActive,
      selected: isSel,
      onClick: onRowClick ? () => onRowClick(row) : undefined
    }, selectable ? /*#__PURE__*/React.createElement("td", {
      style: tdStyle()
    }, /*#__PURE__*/React.createElement(Checkbox, {
      checked: isSel,
      onChange: () => toggleRow(k)
    })) : null, columns.map(col => /*#__PURE__*/React.createElement("td", {
      key: col.key,
      style: {
        ...tdStyle(),
        // Multi-line cells get breathing room so text never touches the row borders.
        padding: col.wrap ? '12px 12px' : '0 12px',
        lineHeight: col.wrap ? 1.5 : undefined,
        textAlign: col.align === 'left' ? 'left' : 'center',
        fontFamily: col.mono ? 'var(--font-mono)' : undefined,
        fontVariantNumeric: col.mono ? 'tabular-nums' : undefined,
        color: col.muted ? 'var(--text-muted)' : undefined,
        whiteSpace: col.wrap ? 'normal' : 'nowrap'
      }
    }, col.render ? col.render(row) : row[col.key])));
  })))), footer ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      gap: 'var(--space-5)',
      padding: '8px 12px',
      borderTop: 'var(--border-width) solid var(--border-subtle)',
      background: 'var(--n-25)',
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, footer) : null);
}
function Row({
  children,
  h,
  active,
  selected,
  onClick
}) {
  const [hover, setHover] = React.useState(false);
  const bg = active ? 'var(--surface-selected)' : selected ? 'var(--accent-subtle)' : hover && onClick ? 'var(--surface-hover)' : 'transparent';
  return /*#__PURE__*/React.createElement("tr", {
    onClick: onClick,
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
    style: {
      height: h,
      background: bg,
      cursor: onClick ? 'pointer' : 'default',
      transition: 'background-color var(--dur-instant) var(--ease-standard)',
      boxShadow: active ? 'inset 2px 0 0 var(--accent)' : 'none'
    }
  }, children);
}
function thStyle(width) {
  return {
    width,
    padding: '0 12px',
    height: 34,
    font: 'var(--fw-semibold) var(--text-2xs)/1 var(--font-sans)',
    letterSpacing: 'var(--track-label)',
    textTransform: 'uppercase',
    color: 'var(--text-muted)',
    background: 'var(--n-25)',
    borderBottom: 'var(--border-width) solid var(--border-default)',
    whiteSpace: 'nowrap',
    textAlign: 'left'
  };
}
function tdStyle() {
  return {
    padding: '0 12px',
    borderBottom: 'var(--border-width) solid var(--border-subtle)',
    color: 'var(--text-primary)',
    verticalAlign: 'middle'
  };
}

export { DataTable };

