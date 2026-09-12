"""Watchlist administration API."""
import os
from datetime import datetime, timedelta, timezone

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')


def in_days(days):
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def test_create_validates_and_normalises_entities(client, actors, entities):
    (a, b, c, d), device = entities
    admin = actors['ADMIN']['headers']
    body = {'entity_type': 'COUNTRY', 'entity_value': 'kp', 'reason': 'FATF Call for Action'}
    assert client.post('/watchlist', json=body, headers=actors['ANALYST']['headers']).status_code == 403
    for bad in ({'entity_type': 'COUNTRY', 'entity_value': 'PRK'}, {'entity_type': 'IP', 'entity_value': '999.1.1.1'},
                {'entity_type': 'ACCOUNT', 'entity_value': '100000000000'}, {'entity_type': 'DEVICE', 'entity_value': 'abc'},
                {'entity_type': 'ACCOUNT', 'entity_value': b.account_number, 'expires_at': in_days(-1)}):
        assert client.post('/watchlist', json={**bad, 'reason': 'Kiểm thử'}, headers=admin).status_code == 422, bad
    ip = client.post('/watchlist', json={'entity_type': 'IP', 'entity_value': ' 2001:DB8::1 ', 'reason': 'IP proxy'},
                     headers=admin)
    assert ip.status_code == 201 and ip.json()['entity_value'] == '2001:db8::1'
    assert ip.json()['watchlist_code'].startswith('WL-')
    duplicate = client.post('/watchlist', json={'entity_type': 'IP', 'entity_value': '2001:db8::1', 'reason': 'Trùng'},
                            headers=admin)
    assert duplicate.status_code == 409
    device_entry = client.post('/watchlist', json={'entity_type': 'DEVICE', 'entity_value': device.device_fingerprint.upper(),
                                                   'reason': 'Thiết bị thu giữ'}, headers=admin)
    assert device_entry.status_code == 201 and device_entry.json()['entity_value'] == device.device_fingerprint
    for entry in (ip.json(), device_entry.json()):
        client.delete(f"/watchlist/{entry['watchlist_id']}", params={'reason': 'Dọn dữ liệu kiểm thử'}, headers=admin)


def test_patch_keeps_expiry_unless_it_is_sent(client, actors, entities):
    (a, b, c, d), device = entities
    admin = actors['ADMIN']['headers']
    created = client.post('/watchlist', json={'entity_type': 'ACCOUNT', 'entity_value': b.account_number,
                                              'reason': 'Tài khoản nhận tiền lừa đảo', 'expires_at': in_days(30)},
                          headers=admin)
    assert created.status_code == 201
    entry_id, expiry = created.json()['watchlist_id'], created.json()['expires_at']
    path = f'/watchlist/{entry_id}'
    # Regression: a PATCH without expires_at used to wipe the expiry date.
    kept = client.patch(path, json={'reason': 'Cập nhật lý do theo công văn mới'}, headers=admin)
    assert kept.status_code == 200 and kept.json()['expires_at'] == expiry
    assert client.patch(path, json={'reason': 'Hạn trong quá khứ', 'expires_at': in_days(-1)}, headers=admin).status_code == 422
    cleared = client.patch(path, json={'reason': 'Theo dõi không thời hạn', 'expires_at': None}, headers=admin)
    assert cleared.json()['expires_at'] is None

    deactivated = client.delete(path, params={'reason': 'Đã xác minh hợp lệ'}, headers=admin)
    assert deactivated.status_code == 200 and deactivated.json()['is_active'] is False
    replacement = client.post('/watchlist', json={'entity_type': 'ACCOUNT', 'entity_value': b.account_number,
                                                  'reason': 'Theo dõi lại'}, headers=admin)
    assert replacement.status_code == 201
    # Only one active entry per entity: re-activating the old one conflicts.
    assert client.patch(path, json={'reason': 'Kích hoạt lại', 'is_active': True}, headers=admin).status_code == 409
    listed = client.get('/watchlist', params={'q': b.account_number}, headers=actors['ANALYST']['headers']).json()
    assert {row['watchlist_id'] for row in listed} == {entry_id, replacement.json()['watchlist_id']}
    client.delete(f"/watchlist/{replacement.json()['watchlist_id']}", params={'reason': 'Dọn dữ liệu kiểm thử'},
                  headers=admin)
