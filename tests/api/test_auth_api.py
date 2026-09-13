"""Authentication API: sessions, refresh rotation, lockout, password and profile changes."""
import os

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

from app.core.config import settings
from tests.support.factories import PASSWORD, make_user

NEW_PASSWORD = 'AnotherPassword123!'


def login(client, username, password=PASSWORD):
    return client.post('/auth/login', json={'username': username, 'password': password})


def bearer(tokens):
    return {'Authorization': 'Bearer ' + tokens['access_token']}


def test_login_me_refresh_rotation_and_logout(client, db):
    user = make_user(db, 'ANALYST')
    tokens = login(client, user['name']).json()
    me = client.get('/auth/me', headers=bearer(tokens)).json()
    assert (me['username'], me['role_key'], me['home']) == (user['name'], 'analyst', 'dashboard')
    rotated = client.post('/auth/refresh', json={'refresh_token': tokens['refresh_token']})
    assert rotated.status_code == 200
    # Refresh tokens are single use: rotation revokes the previous one.
    assert client.post('/auth/refresh', json={'refresh_token': tokens['refresh_token']}).status_code == 401
    # An access token is not accepted where a refresh token is required.
    assert client.post('/auth/refresh', json={'refresh_token': tokens['access_token']}).status_code == 401
    latest = rotated.json()['refresh_token']
    assert client.post('/auth/logout', json={'refresh_token': latest}).status_code == 200
    assert client.post('/auth/refresh', json={'refresh_token': latest}).status_code == 401


def test_lockout_after_repeated_failures_and_admin_unlock(client, db, actors):
    user = make_user(db, 'ANALYST')
    for _ in range(settings.login_max_failures - 1):
        assert login(client, user['name'], 'wrong-password').status_code == 401
    assert login(client, user['name'], 'wrong-password').status_code == 429
    # Locked even with the right password; the counter ignores letter case.
    assert login(client, user['name']).status_code == 429
    assert login(client, user['name'].upper()).status_code == 429
    admin = actors['ADMIN']['headers']
    listed = client.get('/users', params={'q': user['name']}, headers=admin).json()
    assert listed[0]['login_locked_until'] is not None
    path = f"/users/{user['id']}/unlock-login"
    body = {'reason': 'Đã xác minh chủ tài khoản qua điện thoại'}
    assert client.post(path, json=body, headers=actors['ANALYST']['headers']).status_code == 403
    assert client.post(path, json=body, headers=admin).status_code == 200
    assert client.post(path, json=body, headers=admin).status_code == 409
    assert login(client, user['name']).status_code == 200


def test_password_change_revokes_other_sessions(client, db):
    user = make_user(db, 'COMPLIANCE_OFFICER')
    tokens = login(client, user['name']).json()
    path, auth = '/auth/change-password', bearer(tokens)
    assert client.post(path, json={'current_password': 'wrong', 'new_password': NEW_PASSWORD}, headers=auth).status_code == 400
    assert client.post(path, json={'current_password': PASSWORD, 'new_password': 'short'}, headers=auth).status_code == 422
    assert client.post(path, json={'current_password': PASSWORD, 'new_password': PASSWORD}, headers=auth).status_code == 422
    assert client.post(path, json={'current_password': PASSWORD, 'new_password': NEW_PASSWORD}, headers=auth).status_code == 200
    assert client.post('/auth/refresh', json={'refresh_token': tokens['refresh_token']}).status_code == 401
    assert login(client, user['name']).status_code == 401
    second_session = login(client, user['name'], NEW_PASSWORD).json()
    # Regression: changing the password again after a fresh login must persist;
    # neither the original nor the previous password may become valid again.
    third_password = 'ThirdPassword456!'
    assert client.post(path, json={'current_password': NEW_PASSWORD, 'new_password': third_password},
                       headers=bearer(second_session)).status_code == 200
    assert login(client, user['name']).status_code == 401
    assert login(client, user['name'], NEW_PASSWORD).status_code == 401
    assert login(client, user['name'], third_password).status_code == 200


def test_profile_update_and_avatar_validation(client, db):
    first, second = make_user(db, 'ANALYST'), make_user(db, 'ANALYST')
    auth = first['headers']
    updated = client.patch('/auth/me', json={'full_name': 'Nguyễn Văn Kiểm', 'email': first['name'] + '@tmfd.example'},
                           headers=auth)
    assert updated.status_code == 200 and updated.json()['full_name'] == 'Nguyễn Văn Kiểm'
    # Email uniqueness is case-insensitive.
    taken = client.patch('/auth/me', json={'full_name': 'Trùng email', 'email': second['name'] + '@TMFD.TEST'},
                         headers=auth)
    assert taken.status_code == 409
    assert client.put('/auth/me/avatar', json={'avatar': 'data:image/gif;base64,R0lGOD'}, headers=auth).status_code == 422
    png = client.put('/auth/me/avatar', json={'avatar': 'data:image/png;base64,iVBORw0KGgo='}, headers=auth)
    assert png.json()['avatar_url'].startswith('data:image/png')
    assert client.put('/auth/me/avatar', json={'avatar': None}, headers=auth).json()['avatar_url'] is None


def test_deactivated_user_loses_access_immediately(client, db, actors):
    user = make_user(db, 'ANALYST')
    assert client.get('/auth/me', headers=user['headers']).status_code == 200
    body = {'role': 'ANALYST', 'is_active': False, 'reason': 'Nhân viên nghỉ việc'}
    assert client.patch(f"/users/{user['id']}", json=body, headers=actors['ADMIN']['headers']).status_code == 200
    assert client.get('/auth/me', headers=user['headers']).status_code == 401


def test_admin_cannot_demote_or_disable_own_account(client, actors):
    admin = actors['ADMIN']
    for body in ({'role': 'ANALYST', 'is_active': True, 'reason': 'Tự hạ quyền'},
                 {'role': 'ADMIN', 'is_active': False, 'reason': 'Tự vô hiệu hoá'}):
        assert client.patch(f"/users/{admin['id']}", json=body, headers=admin['headers']).status_code == 409
