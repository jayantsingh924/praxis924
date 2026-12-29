# Praxis924 — WebSocket connection manager + async Redis subscriber (the "live" side).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# This is the ASYNC counterpart to `messaging_events.py` (which does sync publish +
# room presence). One instance runs per backend worker:
#   - keeps a registry of the WebSockets connected to THIS worker,
#   - subscribes to the shared Redis channel and pushes each event to the right
#     locally-connected sockets — so an event published by ANY worker reaches a
#     recipient connected to THIS worker (cross-worker fan-out).
#
# Routing of an event to sockets:
#   - events carrying `recipient_ids` (message, read) → delivered to those users'
#     sockets wherever they are (participants get it whether or not they're viewing);
#   - events without it (typing, presence) → delivered only to users currently
#     "in the room" (viewing that conversation), minus the originator.

import asyncio
import json
import logging

import redis.asyncio as aioredis

from app.core.config import settings
from app.domains.community.services.messaging_events import EVENT_CHANNEL

logger = logging.getLogger("Praxis924.Messaging")


class ConnectionManager:
    def __init__(self):
        # user_id (str) -> set of connected WebSocket objects on THIS worker
        self._sockets: dict[str, set] = {}
        # conversation_id (str) -> set of user_ids currently viewing it (local)
        self._rooms: dict[str, set[str]] = {}
        self._redis = None
        self._task: asyncio.Task | None = None

    # --- socket registry ---
    async def connect(self, user_id: str, websocket, subprotocol: str | None = None) -> None:
        await websocket.accept(subprotocol=subprotocol)
        self._sockets.setdefault(user_id, set()).add(websocket)

    def disconnect(self, user_id: str, websocket) -> None:
        socks = self._sockets.get(user_id)
        if socks:
            socks.discard(websocket)
            if not socks:
                self._sockets.pop(user_id, None)
        # If the user has no sockets left on this worker, drop them from all rooms.
        if user_id not in self._sockets:
            for viewers in self._rooms.values():
                viewers.discard(user_id)

    # --- rooms (who is viewing what, on this worker) ---
    def join_room(self, conversation_id: str, user_id: str) -> None:
        self._rooms.setdefault(conversation_id, set()).add(user_id)

    def leave_room(self, conversation_id: str, user_id: str) -> None:
        viewers = self._rooms.get(conversation_id)
        if viewers:
            viewers.discard(user_id)

    # --- delivery ---
    async def _send_to_user(self, user_id: str, data: str) -> None:
        for ws in list(self._sockets.get(user_id, ())):
            try:
                await ws.send_text(data)
            except Exception:  # noqa: BLE001 - a dead socket shouldn't break the fan-out
                pass

    async def _dispatch(self, event: dict) -> None:
        data = json.dumps(event, default=str)
        recipients = event.get("recipient_ids")
        if recipients is not None:
            for uid in recipients:
                await self._send_to_user(str(uid), data)
            return
        # Room-scoped (typing/presence): only users currently viewing, minus originator.
        cid = str(event.get("conversation_id"))
        originator = str(event.get("user_id")) if event.get("user_id") else None
        for uid in list(self._rooms.get(cid, ())):
            if uid == originator:
                continue
            await self._send_to_user(uid, data)

    # --- Redis subscriber lifecycle (started/stopped from the app lifespan) ---
    async def start(self) -> None:
        if self._task is not None:
            return
        if not settings.REDIS_URL:
            logger.warning("Messaging WS subscriber disabled: REDIS_URL is empty.")
            return
        # The Redis client is (re)created INSIDE the loop so a startup race (backend
        # up before Redis) or a transient outage never leaves the loop dead.
        self._task = asyncio.create_task(self._run())
        logger.info("Messaging WS subscriber started.")

    async def _run(self) -> None:
        """Subscribe to the backplane and fan events out to local sockets, forever.
        Any transient Redis error reconnects with capped backoff — the loop must
        never die permanently, or this worker's live delivery would stop until a
        full process restart."""
        backoff = 1
        while True:
            pubsub = None
            try:
                if self._redis is None:
                    self._redis = aioredis.from_url(settings.REDIS_URL)
                pubsub = self._redis.pubsub()
                await pubsub.subscribe(EVENT_CHANNEL)
                backoff = 1  # connected — reset backoff
                async for msg in pubsub.listen():
                    if msg.get("type") != "message":
                        continue
                    try:
                        event = json.loads(msg["data"])
                    except Exception:  # noqa: BLE001
                        continue
                    await self._dispatch(event)
            except asyncio.CancelledError:
                raise
            except Exception as e:  # noqa: BLE001
                logger.warning("Messaging WS subscriber error (%s) — reconnecting in %ss.", e, backoff)
                try:
                    if self._redis is not None:
                        await self._redis.aclose()
                except Exception:  # noqa: BLE001
                    pass
                self._redis = None
                await asyncio.sleep(backoff)  # CancelledError here propagates out — intended
                backoff = min(backoff * 2, 30)

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
            self._task = None
        if self._redis is not None:
            try:
                await self._redis.aclose()
            except Exception:  # noqa: BLE001
                pass


ws_manager = ConnectionManager()
