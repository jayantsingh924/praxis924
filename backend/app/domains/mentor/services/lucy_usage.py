# Praxis924 — the one per-learner AI allowance: Lucy chat, Explain code and Explain differently.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A place in the allowance is RESERVED before the model is called, then committed when the
learner got an answer or released when they did not. Checking first and counting later let
several requests sent together all pass the same check.

    hold = lucy_usage.reserve(user_id, fail_open=...)   # raises LimitReached: no LLM call made
    ... call the model ...
    hold.commit()   or   hold.release()

A reservation left behind by a crash expires on its own (HOLD_SECONDS), so it never eats
into the learner's day.

REDIS DOWN: the counter is a cache, not a system of record. Lucy chat passes fail_open=True,
because a Redis blip must not take the mentor down to enforce a soft quota
(specs/lucy-usage-limits). The two explain features pass fail_open=False: nothing depends on
them, so they stop rather than spend without a limit.
"""

import logging
import time
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

import redis

from app.core.config import settings

logger = logging.getLogger("Praxis924.LucyUsage")

# Machine-readable codes carried to the client, so a refusal is distinguishable from a
# provider failure or a crash, and "slow down" from "you're out of turns for today".
LIMIT_ERROR_CODE = "lucy_daily_limit_exceeded"
RATE_ERROR_CODE = "lucy_rate_limited"

HOLD_SECONDS = 600
_RECONNECT_SECONDS = 5

_client = None
_retry_at = 0.0


class LimitReached(Exception):
    """The learner is out of turns for today, or sending too fast."""

    def __init__(self, code: str, limit: int):
        super().__init__(code)
        self.code = code
        self.limit = limit


class UsageUnavailable(Exception):
    """Redis cannot be reached, and the caller asked not to go on without it."""


def redis_client():
    """The shared connection, or None. A failed connection is tried again after a few
    seconds, so starting before Redis does not switch the limits off until a restart."""
    global _client, _retry_at
    if _client is not None:
        return _client
    if time.monotonic() < _retry_at:
        return None
    try:
        client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        client.ping()
        _client = client
    except Exception as exc:
        logger.warning("Redis unavailable (%s) — AI allowance cannot be counted.", exc)
        _retry_at = time.monotonic() + _RECONNECT_SECONDS
    return _client


def _day_key(user_id: UUID, day: str) -> str:
    return f"lucy:usage:{user_id}:{day}"


def _holds_key(user_id: UUID) -> str:
    return f"lucy:holds:{user_id}"


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# KEYS: minute counter, day counter, reservations (a sorted set scored by expiry time).
# ARGV: minute limit, day limit, token, now, expiry.
# The minute counter also counts refused attempts, as a rate limiter should.
_RESERVE = """
local per_minute, per_day = tonumber(ARGV[1]), tonumber(ARGV[2])
if per_minute > 0 then
  local n = redis.call('INCR', KEYS[1])
  redis.call('EXPIRE', KEYS[1], 120)
  if n > per_minute then return 'rate' end
end
redis.call('ZREMRANGEBYSCORE', KEYS[3], '-inf', ARGV[4])
if per_day > 0 then
  local used = tonumber(redis.call('GET', KEYS[2]) or '0') + redis.call('ZCARD', KEYS[3])
  if used >= per_day then return 'day' end
end
redis.call('ZADD', KEYS[3], ARGV[5], ARGV[3])
redis.call('EXPIRE', KEYS[3], 1200)
return 'ok'
"""

# The day's counter lives 48h: a UTC day plus slack, so counters clean themselves up.
_COMMIT = """
redis.call('ZREM', KEYS[2], ARGV[1])
redis.call('INCR', KEYS[1])
redis.call('EXPIRE', KEYS[1], 172800)
return 1
"""


class Reservation:
    """One place in a learner's allowance. Settled once; later calls do nothing. Settling
    never raises: a counter write must not fail an answer that is already there."""

    def __init__(self, user_id: UUID, day: str, token: Optional[str]):
        self._user_id, self._day = user_id, day
        self._token = token   # None: Redis was down and the turn was let through uncounted

    def _settle(self, run) -> None:
        token, self._token = self._token, None
        client = redis_client() if token else None
        if client is None:
            return
        try:
            run(client, token)
        except Exception:
            logger.warning("AI allowance could not be settled — it will expire on its own.")

    def commit(self) -> None:
        """The learner got an answer: count it, on the day it was asked."""
        self._settle(lambda client, token: client.eval(
            _COMMIT, 2, _day_key(self._user_id, self._day), _holds_key(self._user_id), token))

    def release(self) -> None:
        """The learner got nothing: give the place back."""
        self._settle(lambda client, token: client.zrem(_holds_key(self._user_id), token))


def reserve(user_id: UUID, *, fail_open: bool) -> Reservation:
    """Take one place in the allowance, checking the day and the minute in one atomic step."""
    now, day = time.time(), _today()
    per_minute, per_day = settings.LUCY_PER_MINUTE_LIMIT, settings.LUCY_DAILY_TURN_LIMIT
    token = uuid4().hex
    client = redis_client()
    verdict = None
    if client is not None:
        try:
            verdict = client.eval(
                _RESERVE, 3,
                f"lucy:rpm:{user_id}:{int(now // 60)}", _day_key(user_id, day), _holds_key(user_id),
                per_minute, per_day, token, now, now + HOLD_SECONDS,
            )
        except Exception:
            logger.warning("AI allowance could not be read.", exc_info=True)
    if verdict is None:
        if fail_open:
            return Reservation(user_id, day, None)
        raise UsageUnavailable()
    if verdict in (b"rate", "rate"):
        raise LimitReached(RATE_ERROR_CODE, per_minute)
    if verdict in (b"day", "day"):
        raise LimitReached(LIMIT_ERROR_CODE, per_day)
    return Reservation(user_id, day, token)


def usage_today(user_id: UUID) -> int:
    """Turns this learner has used today. 0 when the counter is unavailable."""
    client = redis_client()
    try:
        return int(client.get(_day_key(user_id, _today())) or 0) if client else 0
    except Exception:
        return 0
