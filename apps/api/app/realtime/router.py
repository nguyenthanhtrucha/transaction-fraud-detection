"""WebSocket stream of realtime console events (new alerts, queue changes).

Auth: the access token is passed as a query parameter because browsers cannot set
headers on a WebSocket handshake (app.core.log_filters keeps it out of server logs).
The token's user must still exist and be active. The socket forwards messages
published on the Redis `tmfd:events` channel by the worker and the API.
"""
import asyncio
import contextlib
import logging
from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from redis import asyncio as aioredis
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.security import decode_token
from app.db.models import User
from app.db.session import SessionLocal
from app.realtime.events import CHANNEL

router = APIRouter(tags=["realtime"])
log = logging.getLogger("tmfd.realtime")


def _active_user(subject) -> bool:
    """A disabled or deleted account must not keep receiving events with a still-valid token."""
    try:
        user_id = UUID(str(subject))
    except ValueError:
        return False
    with SessionLocal() as db:
        user = db.get(User, user_id)
        return bool(user and user.is_active)


@router.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket, token: str = Query(...)):
    payload = decode_token(token)
    # Accept before rejecting: closing an un-accepted socket becomes an HTTP 403 and
    # the browser only sees code 1006, so it could not tell it must refresh its token.
    await websocket.accept()
    if (not payload or payload.get("type") != "access"
            or not await run_in_threadpool(_active_user, payload.get("sub"))):
        await websocket.close(code=4401)
        return

    conn = aioredis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=2)
    pubsub = conn.pubsub()
    try:
        await pubsub.subscribe(CHANNEL)
    except Exception as exc:
        # Redis is optional for the console: close quietly, the client backs off and retries.
        log.warning("Realtime unavailable (%s)", type(exc).__name__)
        with contextlib.suppress(Exception):
            await conn.aclose()
        await websocket.close(code=1011)
        return

    async def forward():
        async for message in pubsub.listen():
            if message.get("type") == "message":
                await websocket.send_text(message["data"])

    async def keepalive():
        while True:
            await asyncio.sleep(25)
            await websocket.send_json({"type": "ping"})

    async def drain_client():
        # Consume (and ignore) inbound frames so disconnects are detected promptly.
        while True:
            await websocket.receive_text()

    tasks = [asyncio.create_task(forward()), asyncio.create_task(keepalive()),
             asyncio.create_task(drain_client())]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    except WebSocketDisconnect:
        pass
    except Exception as exc:  # pragma: no cover - network noise
        log.warning("WebSocket closed after %s", type(exc).__name__)
    finally:
        for task in tasks:
            task.cancel()
        with contextlib.suppress(Exception):
            await pubsub.unsubscribe(CHANNEL)
            await pubsub.aclose()
            await conn.aclose()
        with contextlib.suppress(Exception):
            await websocket.close()
