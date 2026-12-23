# Praxis924 — login brute-force throttling.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Counts FAILED login attempts per account and per IP in Redis over a rolling
# window and refuses further attempts past the limit. Before this, /auth/token had
# no attempt limit at all: the only ceiling was nginx's global 20r/s across the
# whole API, which permits roughly a million password guesses a day from one host.
#
# Two counters, deliberately:
#   - per ACCOUNT, because an attacker spraying one password across a botnet never
#     trips a per-IP limit;
#   - per IP, because credential stuffing walks a leaked list across many accounts
#     and never trips a per-account limit.
# Either alone leaves an open door.
#
# THROTTLE, NOT LOCKOUT. Counters expire on their own after the window and a
# successful login clears the account counter. A permanent lockout would hand
# anyone who knows your email a denial-of-service button against your account.
#
# FAIL-OPEN when Redis is down, matching lucy_usage: this is an abuse damper, not
# an authorization decision, and the password check still runs regardless. Failing
# closed would convert a Redis blip into a total login outage — locking out every
# legitimate user to inconvenience an attacker who can simply wait.

import logging
from typing import Optional

import redis

from app.core.config import settings

logger = logging.getLogger("Praxis924.LoginGuard")

_KEY_PREFIX = "auth:fail:"
# Machine-readable code so the client can say "too many attempts, wait" rather
# than "wrong password", which would send a legitimate user into a retry loop
# that only extends their own lockout.
THROTTLED_ERROR_CODE = "login_throttled"

_client = None
_client_ready = False


def _redis():
    """Lazily connect once per process. A failed connection is remembered as None
    (fail-open) and retried on next start — same posture as lucy_usage/llm_service."""
    global _client, _client_ready
    if _client_ready:
        return _client
    _client_ready = True
    try:
        _client = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        _client.ping()
    except Exception as exc:
        logger.warning("Redis unavailable (%s) — login throttling disabled (fail-open).", exc)
        _client = None
    return _client


def _account_key(email: str) -> str:
    # Lowercased so "Bob@x.com" and "bob@x.com" share a bucket; an attacker must
    # not get a fresh allowance just by changing capitalisation.
    return f"{_KEY_PREFIX}acct:{(email or '').strip().lower()}"


def _ip_key(ip: str) -> str:
    return f"{_KEY_PREFIX}ip:{ip}"


def _count(client, key: str) -> int:
    try:
        return int(client.get(key) or 0)
    except Exception:  # pragma: no cover - fail-open
        return 0


def is_throttled(email: str, ip: Optional[str]) -> bool:
    """True only when we are CERTAIN a limit is exceeded. Any doubt — limits
    disabled, Redis down, read error — resolves to False (see fail-open)."""
    client = _redis()
    if client is None:
        return False

    if settings.LOGIN_MAX_FAILURES_PER_ACCOUNT > 0:
        if _count(client, _account_key(email)) >= settings.LOGIN_MAX_FAILURES_PER_ACCOUNT:
            logger.warning("Login throttled for account=%s (ip=%s)", email, ip)
            return True

    if ip and settings.LOGIN_MAX_FAILURES_PER_IP > 0:
        if _count(client, _ip_key(ip)) >= settings.LOGIN_MAX_FAILURES_PER_IP:
            logger.warning("Login throttled for ip=%s", ip)
            return True

    return False


def record_failure(email: str, ip: Optional[str]) -> None:
    """Count one failed attempt against both buckets.

    The TTL is set on first increment only, so the window is fixed from the first
    failure rather than sliding forward with each one — otherwise an attacker
    hammering continuously would keep pushing their own expiry back and the
    counter would never reset for the legitimate user behind the same IP."""
    client = _redis()
    if client is None:
        return
    window = max(1, settings.LOGIN_FAILURE_WINDOW_MINUTES) * 60
    for key in filter(None, [_account_key(email), _ip_key(ip) if ip else None]):
        try:
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.expire(key, window, nx=True)
            pipe.execute()
        except Exception as exc:  # pragma: no cover - fail-open
            logger.warning("Could not record login failure for %s: %s", key, exc)


def clear_account(email: str) -> None:
    """Wipe the account counter after a successful sign-in.

    Only the ACCOUNT bucket is cleared, never the IP one: an attacker who owns a
    single valid account on a box could otherwise log into it repeatedly to reset
    the IP counter and brute-force every other account from the same address.
    """
    client = _redis()
    if client is None:
        return
    try:
        client.delete(_account_key(email))
    except Exception as exc:  # pragma: no cover - fail-open
        logger.warning("Could not clear login failures for %s: %s", email, exc)


def retry_after_seconds() -> int:
    """Advertised cool-off, for the client's Retry-After header."""
    return max(1, settings.LOGIN_FAILURE_WINDOW_MINUTES) * 60


# ── Registration ─────────────────────────────────────────────────────────────
# /register answers "is this email taken?" with a 400, which is a usable account
# oracle. Suppressing that message would cost real signup UX (a returning user
# genuinely needs to be told to sign in instead), so the message stays and the
# ORACLE IS RATE-LIMITED instead: fine for one honest mistake, useless for
# walking a list of addresses. This narrows the hole rather than closing it —
# see docs/project-plan.md §4.

_REGISTER_PREFIX = "auth:register:"


def _register_key(ip: str) -> str:
    return f"{_REGISTER_PREFIX}{ip}"


def is_register_throttled(ip: Optional[str]) -> bool:
    client = _redis()
    if client is None or not ip or settings.REGISTER_MAX_PER_IP <= 0:
        return False
    if _count(client, _register_key(ip)) >= settings.REGISTER_MAX_PER_IP:
        logger.warning("Registration throttled for ip=%s", ip)
        return True
    return False


def record_register_attempt(ip: Optional[str]) -> None:
    """Counted on every ATTEMPT, not just successes — a duplicate-email rejection
    is precisely the probe being limited, so charging only for successes would
    leave enumeration unmetered."""
    client = _redis()
    if client is None or not ip:
        return
    window = max(1, settings.REGISTER_WINDOW_MINUTES) * 60
    try:
        pipe = client.pipeline()
        pipe.incr(_register_key(ip))
        pipe.expire(_register_key(ip), window, nx=True)
        pipe.execute()
    except Exception as exc:  # pragma: no cover - fail-open
        logger.warning("Could not record registration attempt for %s: %s", ip, exc)


def register_retry_after_seconds() -> int:
    return max(1, settings.REGISTER_WINDOW_MINUTES) * 60


# ── Public email-verify and resend (fix-first-learner-onboarding D12) ─────────
# Both are reachable signed out, so both are metered per IP. Same budget and window as
# registration: a verify link is opened once or twice, never dozens of times an hour.

_VERIFY_PREFIX = "auth:verify:"


def _verify_key(ip: str) -> str:
    return f"{_VERIFY_PREFIX}{ip}"


def is_verify_throttled(ip: Optional[str]) -> bool:
    client = _redis()
    if client is None or not ip or settings.REGISTER_MAX_PER_IP <= 0:
        return False
    if _count(client, _verify_key(ip)) >= settings.REGISTER_MAX_PER_IP:
        logger.warning("Email verify throttled for ip=%s", ip)
        return True
    return False


def record_verify_attempt(ip: Optional[str]) -> None:
    client = _redis()
    if client is None or not ip:
        return
    window = max(1, settings.REGISTER_WINDOW_MINUTES) * 60
    try:
        pipe = client.pipeline()
        pipe.incr(_verify_key(ip))
        pipe.expire(_verify_key(ip), window, nx=True)
        pipe.execute()
    except Exception as exc:  # pragma: no cover - fail-open
        logger.warning("Could not record verify attempt for %s: %s", ip, exc)


# ── Live "is this my current password?" check (change-password form) ──────────
# The profile's change-password page checks the Current-password field against
# the account WHILE the learner is still typing, so a typo is flagged before they
# even reach the submit button. That is also a bcrypt oracle handed to anyone
# holding a stolen access token, so it gets its own throttle bucket — same
# account-based policy as login (LOGIN_MAX_FAILURES_PER_ACCOUNT over
# LOGIN_FAILURE_WINDOW_MINUTES), but keyed on user id and namespaced separately
# so a mistyped password here can't burn down the learner's own login attempt
# budget, or vice versa.

_PWCHECK_PREFIX = "pwcheck:fail:"


def _pwcheck_key(user_id: str) -> str:
    return f"{_PWCHECK_PREFIX}{user_id}"


def is_password_check_throttled(user_id: str) -> bool:
    client = _redis()
    if client is None or settings.LOGIN_MAX_FAILURES_PER_ACCOUNT <= 0:
        return False
    if _count(client, _pwcheck_key(user_id)) >= settings.LOGIN_MAX_FAILURES_PER_ACCOUNT:
        logger.warning("Password-check throttled for user=%s", user_id)
        return True
    return False


def record_password_check_failure(user_id: str) -> None:
    client = _redis()
    if client is None:
        return
    window = max(1, settings.LOGIN_FAILURE_WINDOW_MINUTES) * 60
    key = _pwcheck_key(user_id)
    try:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window, nx=True)
        pipe.execute()
    except Exception as exc:  # pragma: no cover - fail-open
        logger.warning("Could not record password-check failure for %s: %s", user_id, exc)


def clear_password_check(user_id: str) -> None:
    client = _redis()
    if client is None:
        return
    try:
        client.delete(_pwcheck_key(user_id))
    except Exception as exc:  # pragma: no cover - fail-open
        logger.warning("Could not clear password-check counter for %s: %s", user_id, exc)


def reset_all() -> None:
    """Drop every counter. FOR TESTS ONLY.

    The test suite drives the API through TestClient, which presents one constant
    client address, so without this every test shares one bucket and the suite
    throttles itself partway through — the failure looks like broken auth rather
    than leaked state. Scoped to this module's key prefix so it can never flush
    an unrelated database.
    """
    client = _redis()
    if client is None:
        return
    try:
        for pattern in (f"{_KEY_PREFIX}*", f"{_REGISTER_PREFIX}*", f"{_PWCHECK_PREFIX}*", f"{_VERIFY_PREFIX}*"):
            keys = list(client.scan_iter(match=pattern, count=500))
            if keys:
                client.delete(*keys)
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not reset login guard counters: %s", exc)
