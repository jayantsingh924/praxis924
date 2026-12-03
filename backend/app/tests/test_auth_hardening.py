# Praxis924 — regression tests for the auth-hardening controls.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Each test here pins a hole that was open before this work. They are written to
# fail loudly if someone removes the control, because every one of these is
# invisible in normal use — nothing in the UI reveals that a password change
# stopped revoking sessions until an incident makes it matter.

import uuid

import pytest

from app.core.config import settings
from app.core.passwords import validate_password_strength
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    token_is_revoked,
)
from app.domains.identity.services import login_guard

STRONG = "correct-horse-9-battery"


def _payload(email: str, password: str = STRONG) -> dict:
    return {
        "email": email,
        "password": password,
        "full_name": "Test Person",
        "experience_level": "1-3_years",
        "target_role": "Python Developer",
    }


def _register_and_login(client, email: str, password: str = STRONG):
    client.post("/api/v1/auth/register", json=_payload(email, password))
    res = client.post("/api/v1/auth/token", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


def _email() -> str:
    return f"u-{uuid.uuid4().hex[:10]}@example.com"


# ── Password strength ────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "weak",
    ["short1a", "password123", "Password2024", "aaaaaaaaaa1", "abcdefghij", "1234567890"],
)
def test_weak_passwords_are_rejected(weak):
    with pytest.raises(ValueError):
        validate_password_strength(weak)


def test_a_reasonable_passphrase_is_accepted():
    assert validate_password_strength(STRONG) == STRONG


def test_registration_rejects_a_weak_password(client):
    res = client.post("/api/v1/auth/register", json=_payload(_email(), "password123"))
    assert res.status_code == 422


# ── Account enumeration ──────────────────────────────────────────────────────
# /register used to answer 400 "The user with this email already exists.", which
# made the uniform response in /forgot-password pointless — you just probed this
# endpoint instead. The original hardening pass rate-limited this route but left
# the oracle open, and nothing here caught it. These tests are the catch.

def test_registering_an_existing_email_is_indistinguishable_from_a_new_one(client):
    taken = _email()
    first = client.post("/api/v1/auth/register", json=_payload(taken))
    assert first.status_code == 201, first.text

    again = client.post("/api/v1/auth/register", json=_payload(taken))
    fresh = client.post("/api/v1/auth/register", json=_payload(_email()))

    # Status AND body must match. Either one differing is a usable oracle.
    assert again.status_code == fresh.status_code == 201
    assert again.json() == fresh.json()


def test_the_duplicate_response_never_names_the_conflict(client):
    taken = _email()
    client.post("/api/v1/auth/register", json=_payload(taken))
    body = client.post("/api/v1/auth/register", json=_payload(taken)).text.lower()

    # Guards the specific words the old 400 leaked, so a well-meaning "friendlier
    # error message" cannot quietly reopen this.
    for leak in ("already exists", "already registered", "taken", "in use"):
        assert leak not in body


def test_a_duplicate_signup_creates_no_second_account(client):
    """Closing the oracle must not silently turn sign-up into an upsert."""
    taken = _email()
    client.post("/api/v1/auth/register", json=_payload(taken))
    client.post("/api/v1/auth/register", json=_payload(taken, "a-different-9-passphrase"))

    res = client.post("/api/v1/auth/token", json={"email": taken, "password": STRONG})
    # The original password still works, so the second attempt neither created a
    # duplicate row nor overwrote the existing credentials.
    assert res.status_code == 200, res.text


# ── Revocation: the core of this work ────────────────────────────────────────

def test_changing_the_password_revokes_existing_access_tokens(client, db_session):
    """The incident case: an attacker holds a token, the owner resets their
    password, and the attacker must be evicted immediately."""
    from app.domains.identity.repositories.user_repository import user_repository

    email = _email()
    tokens = _register_and_login(client, email)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.get("/api/v1/users/me", headers=headers).status_code == 200

    user = user_repository.get_by_email(db_session, email)
    user_repository.update_user(db_session, user, {"password": "a-different-9-passphrase"})

    assert client.get("/api/v1/users/me", headers=headers).status_code == 401


def test_changing_the_password_revokes_refresh_tokens(client, db_session):
    """Without this, /refresh lets a stolen token mint fresh pairs forever and the
    account never actually recovers."""
    from app.domains.identity.repositories.user_repository import user_repository

    email = _email()
    tokens = _register_and_login(client, email)

    user = user_repository.get_by_email(db_session, email)
    user_repository.update_user(db_session, user, {"password": "a-different-9-passphrase"})

    res = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert res.status_code == 401


def test_a_legacy_token_without_tv_still_works_at_version_zero():
    """Tokens minted before this shipped carry no `tv`. They must read as version
    0 and keep working — otherwise deploying this signs out every logged-in user
    at once, which is an outage dressed up as a security fix."""
    assert token_is_revoked({"sub": "x"}, 0) is False
    # ...but the first password change retires them, like any other token.
    assert token_is_revoked({"sub": "x"}, 1) is True


def test_version_comparison_is_exact():
    """The reason this is a counter and not a timestamp: no same-second ambiguity,
    in either direction."""
    assert token_is_revoked({"tv": 3}, 3) is False
    assert token_is_revoked({"tv": 2}, 3) is True
    # A token from the FUTURE (e.g. a stale replica read) is refused too — the
    # safe direction when the two disagree.
    assert token_is_revoked({"tv": 4}, 3) is True


def test_a_freshly_issued_token_is_not_revoked():
    import jose.jwt as jwt_lib

    fresh = create_access_token(uuid.uuid4(), token_version=7)
    payload = jwt_lib.decode(fresh, settings.SECRET_KEY, algorithms=["HS256"])
    assert token_is_revoked(payload, 7) is False


# ── Password reset links are single use ──────────────────────────────────────

def test_a_reset_link_cannot_be_replayed(client, db_session):
    from app.domains.identity.repositories.user_repository import user_repository

    email = _email()
    _register_and_login(client, email)
    user = user_repository.get_by_email(db_session, email)

    token = create_password_reset_token(user.id, user.email)
    first = client.post(
        "/api/v1/auth/reset-password", json={"token": token, "password": "first-new-9-passphrase"}
    )
    assert first.status_code == 200, first.text

    # Same link again — previously this worked for the rest of the hour.
    second = client.post(
        "/api/v1/auth/reset-password", json={"token": token, "password": "second-new-9-passphrase"}
    )
    assert second.status_code == 422


# ── Brute-force throttle ─────────────────────────────────────────────────────

def _redis_available() -> bool:
    return login_guard._redis() is not None


@pytest.mark.skipif(not _redis_available(), reason="login throttling fails open without Redis")
def test_repeated_failures_throttle_the_account(client):
    email = _email()
    _register_and_login(client, email)
    login_guard.reset_all()

    limit = settings.LOGIN_MAX_FAILURES_PER_ACCOUNT
    for _ in range(limit):
        res = client.post("/api/v1/auth/token", json={"email": email, "password": "wrong-9-passphrase"})
        assert res.status_code == 401

    blocked = client.post("/api/v1/auth/token", json={"email": email, "password": "wrong-9-passphrase"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers

    # And the throttle must apply even to the CORRECT password — otherwise an
    # attacker who guesses right on attempt N+1 walks straight through the limit.
    correct = client.post("/api/v1/auth/token", json={"email": email, "password": STRONG})
    assert correct.status_code == 429


@pytest.mark.skipif(not _redis_available(), reason="login throttling fails open without Redis")
def test_a_successful_login_clears_the_account_counter(client):
    email = _email()
    _register_and_login(client, email)
    login_guard.reset_all()

    for _ in range(settings.LOGIN_MAX_FAILURES_PER_ACCOUNT - 1):
        client.post("/api/v1/auth/token", json={"email": email, "password": "wrong-9-passphrase"})

    assert client.post("/api/v1/auth/token", json={"email": email, "password": STRONG}).status_code == 200
    # Counter cleared, so the next mistake starts a fresh streak rather than
    # tipping a user who just proved who they are straight into a lockout.
    assert client.post(
        "/api/v1/auth/token", json={"email": email, "password": "wrong-9-passphrase"}
    ).status_code == 401


# ── Email verification gate ──────────────────────────────────────────────────

def test_unverified_login_is_blocked_only_when_the_flag_is_on(client, monkeypatch):
    email = _email()
    client.post("/api/v1/auth/register", json=_payload(email))

    # Default (flag off): a new account can sign in, so shipping this code does
    # not silently gate every signup on SMTP being healthy.
    assert client.post("/api/v1/auth/token", json={"email": email, "password": STRONG}).status_code == 200

    monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL_FOR_LOGIN", True)
    login_guard.reset_all()
    res = client.post("/api/v1/auth/token", json={"email": email, "password": STRONG})
    assert res.status_code == 401
    assert "verify" in res.json()["error"]["message"].lower()


def test_the_verification_gate_does_not_count_against_the_throttle(client, monkeypatch):
    """An unverified user retrying must not be able to lock their own account —
    and neither must anyone else who knows their address."""
    email = _email()
    client.post("/api/v1/auth/register", json=_payload(email))
    monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL_FOR_LOGIN", True)
    login_guard.reset_all()

    for _ in range(settings.LOGIN_MAX_FAILURES_PER_ACCOUNT + 2):
        res = client.post("/api/v1/auth/token", json={"email": email, "password": STRONG})
        assert res.status_code == 401  # never 429
