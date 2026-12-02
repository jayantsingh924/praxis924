# Praxis924 — messaging real-time backplane (Redis pub/sub + room presence).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# This is the SYNC side of the WebSocket backplane, safe to call from ordinary
# (sync) request handlers and services. It PUBLISHES events to a Redis channel
# and tracks which users are currently "in" a conversation room (a Redis set per
# conversation). The ASYNC subscriber that receives these events and pushes them
# to connected WebSockets lives in `services/ws_manager.py`.
#
# Everything here is best-effort: if Redis is unavailable, publish is a no-op and
# room-presence writes are skipped — messages themselves are always persisted by
# the service regardless. The client is created lazily and re-created on failure,
# so a startup race (backend up before Redis) or a transient outage self-heals
# instead of disabling the backplane for the whole process lifetime.

import json
import logging
import time

import redis

from app.core.config import settings

logger = logging.getLogger("Praxis924.Messaging")

# Single channel carrying all messaging events as JSON; subscribers filter by
# conversation_id. Simpler than per-conversation channels and fine at this scale.
EVENT_CHANNEL = "messaging:events"
_ROOM_KEY = "messaging:room:{cid}"  # Redis set of user_ids currently viewing a conversation
# A room set is normally cleaned by leave/disconnect, but a crashed worker or a
# half-open socket skips that path — expire the set so stale "viewing" state
# self-heals instead of showing someone Online forever. Refreshed on every join.
_ROOM_TTL_SECONDS = 6 * 3600

_redis = None
_last_attempt = 0.0
_RETRY_INTERVAL = 5.0  # don't hammer a down Redis on every call


def _client():
    """Return a live Redis client, (re)connecting lazily. Returns None while Redis
    is unreachable (retried at most every _RETRY_INTERVAL seconds)."""
    global _redis, _last_attempt
    if _redis is not None:
        return _redis
    now = time.time()
    if now - _last_attempt < _RETRY_INTERVAL:
        return None
    _last_attempt = now
    try:
        client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        client.ping()
        _redis = client
        return _redis
    except Exception as e:  # noqa: BLE001
        logger.warning("Messaging: Redis unavailable (%s) — will retry; live delivery degraded meanwhile.", e)
        return None


def _drop_client() -> None:
    """Force a reconnect on the next call after an operation error."""
    global _redis
    _redis = None


def publish_event(event: dict) -> None:
    """Publish a messaging event (`message`/`typing`/`read`/`presence`) to the
    backplane so every worker can push it to its locally-connected sockets."""
    client = _client()
    if not client:
        return
    try:
        client.publish(EVENT_CHANNEL, json.dumps(event, default=str))
    except Exception as e:  # noqa: BLE001
        logger.warning("Messaging publish failed (%s) — event not delivered live (still persisted).", e)
        _drop_client()


def mark_in_room(conversation_id, user_id) -> None:
    """Record that a user is actively viewing a conversation. Called on WS room-join."""
    client = _client()
    if not client:
        return
    try:
        key = _ROOM_KEY.format(cid=conversation_id)
        client.sadd(key, str(user_id))
        client.expire(key, _ROOM_TTL_SECONDS)
    except Exception as e:  # noqa: BLE001
        logger.warning("Messaging mark_in_room failed (%s).", e)
        _drop_client()


def room_members(conversation_id) -> set[str]:
    """User ids currently viewing a conversation, across ALL workers. Read on WS
    room-join to send the joiner a presence snapshot — without it, "Online" only
    ever shows for whoever joins second. Best-effort: empty set when Redis is down."""
    client = _client()
    if not client:
        return set()
    try:
        members = client.smembers(_ROOM_KEY.format(cid=conversation_id))
        return {m.decode() if isinstance(m, bytes) else str(m) for m in members}
    except Exception as e:  # noqa: BLE001
        logger.warning("Messaging room_members failed (%s).", e)
        _drop_client()
        return set()


def clear_from_room(conversation_id, user_id) -> None:
    """Remove a user from a conversation's active-viewers set. Called on WS room-leave/disconnect."""
    client = _client()
    if not client:
        return
    try:
        client.srem(_ROOM_KEY.format(cid=conversation_id), str(user_id))
    except Exception as e:  # noqa: BLE001
        logger.warning("Messaging clear_from_room failed (%s).", e)
        _drop_client()
