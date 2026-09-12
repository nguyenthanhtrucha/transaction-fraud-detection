import { describe, expect, it } from 'vitest';
import { screenConfig } from './screenConfig.js';

const route = (roleKey, screen, id = null) => ({ roleKey, screen, id });

describe('screenConfig', () => {
  it('gives each actor its own list for the same screen name', () => {
    expect(screenConfig(route('analyst', 'alerts'))).toMatchObject({ kind: 'list', list: 'queue' });
    expect(screenConfig(route('compliance', 'alerts'))).toMatchObject({ kind: 'list', list: 'alerts' });
    expect(screenConfig(route('admin', 'alerts'))).toMatchObject({ kind: 'list', list: 'alerts' });
  });

  it('turns home screens into dashboards', () => {
    expect(screenConfig(route('analyst', 'dashboard'))).toMatchObject({ kind: 'dash', dash: 'analystDash' });
    expect(screenConfig(route('compliance', 'overview'))).toMatchObject({ kind: 'dash', dash: 'complianceDash' });
    expect(screenConfig(route('admin', 'threshold'))).toMatchObject({ kind: 'dash', dash: 'threshold' });
  });

  it('maps record ids to detail pages', () => {
    expect(screenConfig(route('analyst', 'alerts', 'uuid'))).toMatchObject({ kind: 'alertDetail', title: 'Cảnh báo' });
    expect(screenConfig(route('compliance', 'approvals', 'uuid'))).toMatchObject({ kind: 'caseWorkspace' });
    expect(screenConfig(route('admin', 'rules', 'TM-01'))).toMatchObject({ kind: 'ruleDetail', title: 'TM-01' });
  });

  it('builds create forms from the "new" id', () => {
    expect(screenConfig(route('admin', 'users', 'new'))).toMatchObject({
      kind: 'create', createKind: 'users', title: 'Thêm người dùng',
    });
  });

  it('shares the profile page and falls back to a placeholder', () => {
    expect(screenConfig(route('compliance', 'profile')).kind).toBe('profile');
    expect(screenConfig(route('analyst', 'nowhere'))).toMatchObject({ kind: 'placeholder', title: 'Màn hình' });
  });
});

