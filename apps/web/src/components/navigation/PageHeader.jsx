// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function PageHeader({
  title,
  titleMeta,
  subtitle,
  breadcrumb,
  actions,
  tabs,
  sticky,
  style
}) {
  return /*#__PURE__*/React.createElement("header", {
    style: {
      display: 'flex',
      flexDirection: 'column',
      gap: 'var(--space-5)',
      padding: 'var(--space-7) var(--content-gutter) 0',
      background: 'var(--surface-card)',
      borderBottom: 'var(--border-width) solid var(--border-default)',
      position: sticky ? 'sticky' : 'static',
      top: 0,
      zIndex: 5,
      ...style
    }
  }, breadcrumb, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'flex-start',
      justifyContent: 'space-between',
      gap: 'var(--space-8)',
      flexWrap: 'wrap'
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      minWidth: 0,
      display: 'flex',
      flexDirection: 'column',
      gap: 4
    }
  }, /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-5)',
      flexWrap: 'wrap'
    }
  }, /*#__PURE__*/React.createElement("h1", {
    style: {
      font: 'var(--type-h1)',
      letterSpacing: 'var(--track-heading)',
      color: 'var(--text-primary)'
    }
  }, title), titleMeta), subtitle ? /*#__PURE__*/React.createElement("p", {
    style: {
      margin: 0,
      font: 'var(--type-body-sm)',
      color: 'var(--text-muted)',
      maxWidth: '72ch',
      textWrap: 'pretty'
    }
  }, subtitle) : null), actions ? /*#__PURE__*/React.createElement("div", {
    style: {
      display: 'flex',
      alignItems: 'center',
      gap: 'var(--space-4)',
      flexWrap: 'wrap'
    }
  }, actions) : null), tabs ? /*#__PURE__*/React.createElement("div", {
    style: {
      marginTop: 'var(--space-1)'
    }
  }, tabs) : /*#__PURE__*/React.createElement("div", {
    style: {
      height: 'var(--space-7)'
    }
  }));
}

export { PageHeader };

