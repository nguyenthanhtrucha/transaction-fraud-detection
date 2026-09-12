"""Logging filters that keep credentials out of server logs.

Browsers cannot send headers on a WebSocket handshake, so the console passes its
access token in the query string (`/ws/alerts?token=...`) and uvicorn would write the
full URL to its logs.
"""
import logging
import re

_TOKEN_QUERY = re.compile(r'([?&](?:token|access_token|refresh_token)=)[^&\s"\']+')
REDACTED = '[REDACTED]'


class RedactTokenQuery(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = _TOKEN_QUERY.sub(r'\1' + REDACTED, message)
        if redacted != message:
            record.msg, record.args = redacted, ()
        return True


def install() -> None:
    """Attach the filter to the uvicorn loggers that print request paths (idempotent)."""
    for name in ('uvicorn.access', 'uvicorn.error'):
        logger = logging.getLogger(name)
        if not any(isinstance(f, RedactTokenQuery) for f in logger.filters):
            logger.addFilter(RedactTokenQuery())
