import React from 'react';

// Vietnamese names put the given name last ("Nguyễn Thanh Mai" → "TM").
export function initialsOf(name) {
  return (name || 'VG')
    .split(/\s+/)
    .filter(Boolean)
    .map((s) => s[0])
    .slice(-2)
    .join('')
    .toUpperCase();
}

// Round user avatar: the uploaded picture when there is one, otherwise initials.
export default function UserAvatar({ user, size = 30 }) {
  const box = {
    width: size,
    height: size,
    flex: '0 0 auto',
    borderRadius: '50%',
  };
  if (user?.avatar_url) {
    return <img src={user.avatar_url} alt="" style={{ ...box, objectFit: 'cover', display: 'block' }} />;
  }
  return (
    <span
      style={{
        ...box,
        background: 'var(--accent)',
        color: 'var(--accent-fg)',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        font: `600 ${Math.round(size * 0.37)}px/1 var(--font-sans)`,
      }}
    >
      {initialsOf(user?.full_name || user?.username)}
    </span>
  );
}

