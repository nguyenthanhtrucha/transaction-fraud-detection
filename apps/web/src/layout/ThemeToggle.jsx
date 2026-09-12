import React, { useEffect, useState } from 'react';
import { Icon } from '../components/core/Icon';

// Light / dark switch for the console. The choice is remembered per browser; the
// theme applies only while the app shell is mounted, so login and landing keep
// their own look.
const KEY = 'tmfd_theme';

function readTheme() {
  try {
    return localStorage.getItem(KEY) === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

export function ThemeToggle() {
  const [theme, setTheme] = useState(readTheme);
  const dark = theme === 'dark';

  useEffect(() => {
    const root = document.documentElement;
    if (dark) root.setAttribute('data-theme', 'dark');
    else root.removeAttribute('data-theme');
    try {
      localStorage.setItem(KEY, theme);
    } catch {
      /* storage disabled — the choice just won't persist */
    }
    return () => root.removeAttribute('data-theme');
  }, [theme, dark]);

  return (
    <button
      type="button"
      onClick={() => setTheme(dark ? 'light' : 'dark')}
      title={dark ? 'Chuyển sang chế độ sáng' : 'Chuyển sang chế độ tối'}
      aria-label={dark ? 'Chuyển sang chế độ sáng' : 'Chuyển sang chế độ tối'}
      aria-pressed={dark}
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: 38,
        height: 38,
        flex: '0 0 auto',
        borderRadius: 'var(--radius-pill)',
        border: '1px solid var(--border-default)',
        background: dark ? 'var(--accent-subtle)' : 'var(--surface-card)',
        color: dark ? 'var(--accent)' : 'var(--text-secondary)',
        boxShadow: dark ? '0 0 14px rgba(182,242,74,.25)' : 'none',
        cursor: 'pointer',
        transition: 'var(--transition-control)',
      }}
    >
      <Icon name={dark ? 'sun' : 'moon'} size={18} strokeWidth={2} />
    </button>
  );
}

