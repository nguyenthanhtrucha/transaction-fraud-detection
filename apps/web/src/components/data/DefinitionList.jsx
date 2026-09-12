// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function DefinitionList({
  items = [],
  columns = 1,
  labelWidth = 128,
  dense,
  style
}) {
  return /*#__PURE__*/React.createElement("dl", {
    style: {
      display: 'grid',
      gridTemplateColumns: 'repeat(' + columns + ',minmax(0,1fr))',
      columnGap: 'var(--space-8)',
      rowGap: dense ? 6 : 10,
      margin: 0,
      ...style
    }
  }, items.map((it, i) => /*#__PURE__*/React.createElement("div", {
    key: it.label + i,
    style: {
      display: 'grid',
      gridTemplateColumns: labelWidth + 'px minmax(0,1fr)',
      gap: 'var(--space-5)',
      alignItems: 'baseline',
      paddingBottom: dense ? 0 : 6,
      borderBottom: dense ? 'none' : 'var(--border-width) solid var(--border-subtle)'
    }
  }, /*#__PURE__*/React.createElement("dt", {
    style: {
      font: 'var(--fw-regular) var(--text-xs)/1.4 var(--font-sans)',
      color: 'var(--text-muted)'
    }
  }, it.label), /*#__PURE__*/React.createElement("dd", {
    style: {
      margin: 0,
      minWidth: 0,
      font: it.mono ? 'var(--fw-medium) var(--text-sm)/1.4 var(--font-mono)' : 'var(--type-body-sm)',
      fontVariantNumeric: it.mono ? 'tabular-nums' : undefined,
      color: 'var(--text-primary)',
      overflowWrap: 'anywhere'
    }
  }, it.value))));
}

export { DefinitionList };

