"""Realtime WebSocket authentication."""
import os

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

from starlette.websockets import WebSocketDisconnect

from tests.support.factories import make_user


def close_code(client, token):
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect(f'/ws/alerts?token={token}') as socket:
            socket.receive_text()
    return closed.value.code


def test_invalid_token_is_closed_with_4401(client):
    assert close_code(client, 'not-a-jwt') == 4401


def test_disabled_user_cannot_subscribe(client, db):
    user = make_user(db, 'ANALYST', active=False)
    token = user['headers']['Authorization'].split()[1]
    assert close_code(client, token) == 4401
