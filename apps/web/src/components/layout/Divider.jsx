// Behaviour unchanged; wrapped as an ESM module.
import React from 'react';

function Divider({
  orientation = 'horizontal',
  label,
  spacing = 'var(--space-6)',
  style
}) {
  if (orientation === 'vertical') {
    return /*#__PURE__*/React.createElement("span", {
      "aria-hidden": "true",
      style: {
        display: 'inline-block',
        width: 1,
        alignSelf: 'stretch',
        minHeight: 16,
        background: 'var(--border-default)',
        margin: '0 ' + spacing,
        ...style
      }
    });
  }
  if (label) {
    return /*#__PURE__*/React.createElement("div", {
      style: {
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-5)',
        margin: spacing + ' 0',
        ...style
      }
    }, /*#__PURE__*/React.createElement("span", {
      style: {
        flex: 1,
        height: 1,
        background: 'var(--border-subtle)'
      }
    }), /*#__PURE__*/React.createElement("span", {
      style: {
        font: 'var(--type-label)',
        letterSpacing: 'var(--track-label)',
        textTransform: 'uppercase',
        color: 'var(--text-faint)'
      }
    }, label), /*#__PURE__*/React.createElement("span", {
      style: {
        flex: 1,
        height: 1,
        background: 'var(--border-subtle)'
      }
    }));
  }
  return /*#__PURE__*/React.createElement("hr", {
    style: {
      border: 0,
      height: 1,
      background: 'var(--border-subtle)',
      margin: spacing + ' 0',
      ...style
    }
  });
}

export { Divider };

