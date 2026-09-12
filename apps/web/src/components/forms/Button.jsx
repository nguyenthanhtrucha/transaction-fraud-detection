// tokens so every primary action uses the system's lime gradient with dark text,
// in both light and dark themes; danger stays red because red carries meaning.
import React from 'react';
import { Icon } from '../core/Icon';

function _extends() { return _extends = Object.assign ? Object.assign.bind() : function (n) { for (var e = 1; e < arguments.length; e++) { var t = arguments[e]; for (var r in t) ({}).hasOwnProperty.call(t, r) && (n[r] = t[r]); } return n; }, _extends.apply(null, arguments); }
const SIZES = {
  sm: {
    h: 28,
    px: 10,
    font: 'var(--text-xs)',
    gap: 6,
    icon: 14
  },
  md: {
    h: 34,
    px: 12,
    font: 'var(--text-sm)',
    gap: 6,
    icon: 16
  },
  lg: {
    h: 40,
    px: 16,
    font: 'var(--text-md)',
    gap: 8,
    icon: 16
  }
};
function tone(variant, hover, active) {
  const map = {
    primary: {
      bg: 'var(--btn-primary-bg)',
      fg: 'var(--btn-primary-fg)',
      bd: 'transparent',
      hb: 'var(--btn-primary-hover)',
      ab: 'var(--btn-primary-press)',
      hbd: 'transparent',
      shadow: 'var(--btn-primary-shadow)'
    },
    secondary: {
      bg: 'var(--surface-card)',
      fg: 'var(--text-primary)',
      bd: 'var(--border-default)',
      hb: 'var(--btn-soft-hover)',
      ab: 'var(--btn-soft-press)',
      hbd: 'var(--btn-soft-border)',
      shadow: 'none'
    },
    ghost: {
      bg: 'transparent',
      fg: 'var(--text-secondary)',
      bd: 'transparent',
      hb: 'var(--btn-soft-hover)',
      ab: 'var(--btn-soft-press)',
      hbd: 'transparent',
      shadow: 'none'
    },
    danger: {
      bg: 'var(--danger-solid)',
      fg: '#fff',
      bd: 'var(--danger-solid)',
      hb: '#8F1417',
      ab: '#7A1114',
      hbd: '#8F1417',
      shadow: 'var(--shadow-1)'
    },
    'danger-quiet': {
      bg: 'var(--surface-card)',
      fg: 'var(--danger-fg)',
      bd: 'var(--danger-bd)',
      hb: 'var(--danger-bg)',
      ab: 'var(--danger-bd)',
      hbd: 'var(--danger-bd)',
      shadow: 'none'
    }
  };
  const t = map[variant] || map.secondary;
  return {
    background: active ? t.ab : hover ? t.hb : t.bg,
    color: t.fg,
    borderColor: hover || active ? t.hbd : t.bd,
    boxShadow: t.shadow
  };
}
function Button({
  children,
  variant = 'secondary',
  size = 'md',
  icon,
  iconRight,
  disabled,
  loading,
  fullWidth,
  onClick,
  type = 'button',
  style,
  ...rest
}) {
  const [hover, setHover] = React.useState(false);
  const [active, setActive] = React.useState(false);
  const s = SIZES[size] || SIZES.md;
  const t = tone(variant, hover && !disabled, active && !disabled);
  // Callers may pass fontSize / fontWeight; fold them into the `font` shorthand so
  // React never mixes a shorthand with its longhands (styling bugs on rerender).
  const { fontSize, fontWeight, ...ownStyle } = style || {};
  const weight = fontWeight || (variant === 'primary' ? 'var(--fw-semibold)' : 'var(--fw-medium)');
  const sizeValue = fontSize == null ? s.font : typeof fontSize === 'number' ? `${fontSize}px` : fontSize;
  return /*#__PURE__*/React.createElement("button", _extends({
    type: type,
    disabled: disabled || loading,
    onClick: onClick,
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => {
      setHover(false);
      setActive(false);
    },
    onMouseDown: () => setActive(true),
    onMouseUp: () => setActive(false),
    style: {
      display: fullWidth ? 'flex' : 'inline-flex',
      width: fullWidth ? '100%' : undefined,
      alignItems: 'center',
      justifyContent: 'center',
      gap: s.gap,
      height: s.h,
      padding: '0 ' + s.px + 'px',
      font: `${weight} ${sizeValue}/1.2 var(--font-sans)`,
      letterSpacing: '.005em',
      border: 'var(--border-width) solid ' + t.borderColor,
      borderRadius: 'var(--radius-button)',
      background: t.background,
      color: t.color,
      boxShadow: disabled ? 'none' : t.boxShadow,
      cursor: disabled || loading ? 'not-allowed' : 'pointer',
      opacity: disabled ? .5 : 1,
      transition: 'var(--transition-control)',
      whiteSpace: 'nowrap',
      ...ownStyle
    }
  }, rest), loading ? /*#__PURE__*/React.createElement(Icon, {
    name: "loader",
    size: s.icon
  }) : icon ? /*#__PURE__*/React.createElement(Icon, {
    name: icon,
    size: s.icon
  }) : null, children, iconRight ? /*#__PURE__*/React.createElement(Icon, {
    name: iconRight,
    size: s.icon
  }) : null);
}

export { Button };

