import { describe, expect, it } from 'vitest';
import { BY_KEY, NAV_BY_ROLE, ROLE_KEY, ROLES, roleFromAny } from './app.js';

const screens = (role) => NAV_BY_ROLE[role].flatMap((section) => section.items.map((item) => item.id));

describe('role vocabulary', () => {
  it('maps role codes and URL slugs both ways', () => {
    for (const [code, role] of Object.entries(ROLES)) {
      expect(ROLE_KEY[code]).toBe(role.key);
      expect(BY_KEY[role.key]).toBe(code);
    }
  });

  it('normalises codes, slugs and the legacy label', () => {
    expect(roleFromAny('analyst')).toBe('ANALYST');
    expect(roleFromAny(' compliance ')).toBe('COMPLIANCE_OFFICER');
    expect(roleFromAny('Administrator')).toBe('ADMIN');
    expect(roleFromAny('auditor')).toBeNull();
    expect(roleFromAny('')).toBeNull();
  });
});

describe('navigation per actor', () => {
  it('includes every role home screen', () => {
    for (const [code, role] of Object.entries(ROLES)) expect(screens(code)).toContain(role.home);
  });

  it('keeps detection configuration and user management with Administrator', () => {
    for (const screen of ['rules', 'threshold', 'watchlist', 'users', 'roles']) {
      expect(screens('ADMIN')).toContain(screen);
      expect(screens('ANALYST')).not.toContain(screen);
      expect(screens('COMPLIANCE_OFFICER')).not.toContain(screen);
    }
  });

  it('keeps approvals with the Compliance Officer and triage with the Analyst', () => {
    expect(screens('COMPLIANCE_OFFICER')).toContain('approvals');
    expect(screens('ANALYST')).not.toContain('approvals');
    expect(screens('ANALYST')).toContain('mywork');
  });
});

