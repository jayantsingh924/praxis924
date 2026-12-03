# Praxis924 — Lucy per-learner daily usage limits.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Counts Lucy turns per learner per UTC day in Redis and refuses further turns
# past the configured limit — BEFORE any LLM call, so a refusal costs nothing.
#
# FAIL-OPEN by design (specs/lucy-usage-limits): the counter is a cache, not a
# system of record. If Redis is unreachable the turn is allowed. Failing closed
# would turn a Redis blip into a total Lucy outage in order to enforce a soft
# quota — strictly worse than briefly over-serving.

import logging
from datetime import datetime, timezone
from uuid import UUID

import redis

from app.core.config import settings

logger = logging.getLogger("Praxis924.LucyUsage")

_KEY_PREFIX = "lucy:usage:"
# Machine-readable code carried to the client so a quota refusal is
# distinguishable from a provider failure or a crash (today stream.ts collapses
# every failure into "Sorry — I couldn't respond right now").
LIMIT_ERROR_CODE = "lucy_daily_limit_exceeded"
# Distinct from the daily code: a per-minute burst refusal ("slow down") is a different
# thing from "you're out of turns for today", and the client should message it differently.
RATE_ERROR_CODE = "lucy_rate_limited"

_client = None
_client_ready = False


def _redis():
    """Lazily connect. A failed connection is remembered as None (fail-open) but
    retried on the next process start, mirroring llm_service's posture."""
    global _client, _client_ready
    if _client_ready:
        return _client
    _client_ready = True
    try:
        _client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        _client.ping()
    except Exception as exc:
        logger.warning("Redis unavailable (%s) — Lucy daily limits disabled (fail-open).", exc)
        _client = None
    return _client


def _key(user_id: UUID) -> str:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"{_KEY_PREFIX}{user_id}:{day}"


def usage_today(user_id: UUID) -> int:
    """Turns this learner has used today. 0 when the counter is unavailable."""
    client = _redis()
    if client is None:
        return 0
    try:
        return int(client.get(_key(user_id)) or 0)
    except Exception:  # pragma: no cover - fail-open
        return 0


def limit_for() -> int:
    return settings.LUCY_DAILY_TURN_LIMIT


def is_exhausted(user_id: UUID) -> bool:
    """True only when we are CERTAIN the learner is over their limit. Any doubt
    (limit disabled, Redis down, read error) resolves to False — see fail-open."""
    limit = limit_for()
    if limit <= 0:
        return False
    client = _redis()
    if client is None:
        return False
    try:
        return int(client.get(_key(user_id)) or 0) >= limit
    except Exception:  # pragma: no cover - fail-open
        logger.warning("Lucy usage read failed — allowing the turn (fail-open).")
        return False


def _minute_key(user_id: UUID) -> str:
    minute = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H-%M")
    return f"lucy:rpm:{user_id}:{minute}"


def per_minute_limit() -> int:
    return settings.LUCY_PER_MINUTE_LIMIT


def is_rate_limited(user_id: UUID) -> bool:
    """True when this learner has exceeded the per-minute BURST cap — the guard the
    daily limit can't provide (a held Ctrl+Enter fires many turns inside one minute
    without touching the daily quota). Counts this attempt (a rate limiter counts even
    refused attempts). FAIL-OPEN: any doubt (limit disabled, Redis down) -> not limited."""
    limit = per_minute_limit()
    if limit <= 0:
        return False
    client = _redis()
    if client is None:
        return False
    try:
        key = _minute_key(user_id)
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, 120)  # the minute lives in the key; 2-min TTL is self-cleaning slack
        count, _ = pipe.execute()
        return int(count) > limit
    except Exception:  # pragma: no cover - fail-open
        logger.warning("Lucy rate-limit check failed — allowing the turn (fail-open).")
        return False


def record_turn(user_id: UUID) -> None:
    """Count one turn. Never raises: a counter write must not fail a turn that
    has otherwise succeeded. The key expires after 48h so counters self-clean
    without a sweeper (a UTC day plus slack for clock skew)."""
    client = _redis()
    if client is None:
        return
    try:
        key = _key(user_id)
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, 48 * 3600)
        pipe.execute()
    except Exception:  # pragma: no cover - fail-open
        logger.warning("Lucy usage increment failed — turn still served.")
