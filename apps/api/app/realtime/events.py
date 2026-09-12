"""Fire-and-forget realtime event fan-out over a Redis pub/sub channel.

The worker process evaluates transactions and creates alerts; the API process
serves the WebSocket. They do not share memory, so a Redis channel is the bridge.
Publishing never raises into the caller — a missing Redis must not fail a job.
"""
import json
import logging
import threading
import time

import redis

from app.core.config import settings

log = logging.getLogger("tmfd.events")

CHANNEL = settings.events_channel

# After a failed publish, skip Redis for a while: otherwise every state change
# (claim alert, open case, …) waits on a connect timeout while Redis is down.
RETRY_AFTER_SECONDS = 30
_down_until = 0.0
_lock = threading.Lock()


def publish(event: dict) -> None:
    global _down_until
    if time.monotonic() < _down_until:
        return
    try:
        conn = redis.Redis.from_url(
            settings.redis_url, decode_responses=True,
            socket_connect_timeout=0.5, socket_timeout=1,
        )
        try:
            conn.publish(CHANNEL, json.dumps(event, default=str))
        finally:
            conn.close()
    except Exception as exc:  # pragma: no cover - best effort
        with _lock:
            _down_until = time.monotonic() + RETRY_AFTER_SECONDS
        log.warning("Realtime publish skipped (%s); next Redis attempt in %ss",
                    type(exc).__name__, RETRY_AFTER_SECONDS)
