"""WebSocket access tokens never reach the server log (security regression)."""
import logging

from app.core.log_filters import REDACTED, RedactTokenQuery, install


def record(message, *args):
    return logging.LogRecord('uvicorn.error', logging.INFO, __file__, 1, message, args, None)


def test_websocket_handshake_token_is_redacted():
    entry = record('%s - "WebSocket %s" [accepted]', ('127.0.0.1', 63588), '/ws/alerts?token=eyJhbGciOi.abc.def')
    RedactTokenQuery().filter(entry)
    assert 'eyJ' not in entry.getMessage()
    assert f'/ws/alerts?token={REDACTED}' in entry.getMessage()


def test_only_credential_parameters_are_touched():
    entry = record('GET %s', '/alerts?q=ALT-1&access_token=secret&limit=5')
    RedactTokenQuery().filter(entry)
    assert entry.getMessage() == f'GET /alerts?q=ALT-1&access_token={REDACTED}&limit=5'
    plain = record('GET %s', '/transactions?q=TXN-1')
    RedactTokenQuery().filter(plain)
    assert plain.getMessage() == 'GET /transactions?q=TXN-1'


def test_install_is_idempotent():
    install()
    install()
    for name in ('uvicorn.access', 'uvicorn.error'):
        assert sum(isinstance(f, RedactTokenQuery) for f in logging.getLogger(name).filters) == 1
