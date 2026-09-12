"""Authorization matrix: each console endpoint accepts exactly the roles the business allows.

Allowed roles may still get 404/409/422 for the dummy identifiers used here — never 403.
Every other role gets 403 before any business logic runs; anonymous calls are refused.
"""
import os
from uuid import uuid4

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

A, C, AD = 'ANALYST', 'COMPLIANCE_OFFICER', 'ADMIN'
ALL = {A, C, AD}
X = str(uuid4())

ENDPOINTS = [
    ('GET', '/transactions', ALL),
    ('GET', f'/transactions/{X}', ALL),
    ('GET', '/alerts', ALL),
    ('GET', f'/alerts/{X}', ALL),
    ('GET', f'/alerts/{X}/explanation', ALL),
    ('POST', f'/alerts/{X}/acknowledge', {A}),
    ('POST', f'/alerts/{X}/dismiss', {A}),
    ('POST', f'/alerts/{X}/case', {A}),
    ('GET', '/cases', ALL),
    ('GET', f'/cases/{X}', ALL),
    ('POST', f'/cases/{X}/transition', {A, C}),
    ('GET', f'/cases/{X}/evidence', ALL),
    ('POST', f'/cases/{X}/evidence', {A}),
    ('GET', f'/evidence/{X}/download', ALL),
    ('GET', '/reports', ALL),
    ('POST', '/reports', {A}),
    ('GET', f'/reports/{X}', ALL),
    ('PATCH', f'/reports/{X}', {A}),
    ('POST', f'/reports/{X}/submit', {A}),
    ('POST', f'/reports/{X}/approve', {C}),
    ('POST', f'/reports/{X}/return', {C}),
    ('GET', f'/reports/{X}/pdf', ALL),
    ('GET', '/rules', ALL),
    ('GET', '/rules/parameter-defaults', {AD}),
    ('GET', '/rules/TM-01/versions', ALL),
    ('PUT', '/rules/TM-01', {AD}),
    ('GET', '/config', ALL),
    ('PUT', '/config/alert_threshold', {AD}),
    ('GET', '/watchlist', ALL),
    ('POST', '/watchlist', {AD}),
    ('PATCH', f'/watchlist/{X}', {AD}),
    ('DELETE', f'/watchlist/{X}', {AD}),
    ('GET', '/users', {AD}),
    ('POST', '/users', {AD}),
    ('PATCH', f'/users/{X}', {AD}),
    ('POST', f'/users/{X}/unlock-login', {AD}),
    ('GET', '/audit-logs', {AD, C}),
    ('GET', '/queue/status', {AD}),
    ('GET', '/queue/jobs', {AD}),
    ('POST', f'/queue/jobs/{X}/redrive', {AD}),
    ('GET', '/dashboard/summary', ALL),
]
IDS = [f'{method} {path.replace(X, "<id>")}' for method, path, _ in ENDPOINTS]


@pytest.mark.parametrize('method, path, allowed', ENDPOINTS, ids=IDS)
def test_role_matrix(client, actors, method, path, allowed):
    for role in sorted(ALL):
        status = client.request(method, path, headers=actors[role]['headers']).status_code
        if role in allowed:
            assert status != 403, (role, status)
        else:
            assert status == 403, (role, status)


@pytest.mark.parametrize('method, path, allowed', ENDPOINTS, ids=IDS)
def test_anonymous_calls_are_refused(client, method, path, allowed):
    assert client.request(method, path).status_code in (401, 403)
