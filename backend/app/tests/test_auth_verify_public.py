# Praxis924 — a new learner can verify, resend and be told why sign-in failed
# (fix-first-learner-onboarding group 9).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""From the 2026-12-20 audit:

  F10: the emailed verify link only worked while signed in, so a learner who could not sign
       in until verified could never verify.
  F11: with REQUIRE_VERIFIED_EMAIL_FOR_LOGIN on, the register page showed "If you already
       have an account, please log in" to someone who had just registered.
  F12: production could run with no SMTP_HOST, so no verify mail was ever sent.
"""
import logging
import uuid
from datetime import timedelta

import pytest
from jose import jwt

from app.core.config import settings
from app.core.security import ALGORITHM, create_access_token, create_email_verify_token, get_password_hash
from app.core.startup_checks import StartupConfigError, check_smtp
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.identity.services import login_guard

PW = "strongPassword123!"


def _user(db, *, verified=False, active=True):
    u = User(email=f"ver-{uuid.uuid4().hex[:8]}@ex.com", password_hash=get_password_hash(PW),
             full_name="V", target_role="Dev", experience_level=ExperienceLevel.fresher,
             email_verified=verified, is_active=active)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture(autouse=True)
def _fresh_counters():
    login_guard.reset_all()
    yield
    login_guard.reset_all()


# ── 9.1 ──────────────────────────────────────────────────────────────────────

def test_signed_out_verify_succeeds(db_session, client):
    user = _user(db_session)
    r = client.post("/api/v1/auth/verify-email", json={"token": create_email_verify_token(user.id, user.email)})
    assert r.status_code == 200, r.text
    assert r.json()["email_verified"] is True and r.json()["user_id"] == str(user.id)
    db_session.refresh(user)
    assert user.email_verified is True


def test_verify_twice_is_fine(db_session, client):
    user = _user(db_session)
    tok = create_email_verify_token(user.id, user.email)
    assert client.post("/api/v1/auth/verify-email", json={"token": tok}).status_code == 200
    assert client.post("/api/v1/auth/verify-email", json={"token": tok}).status_code == 200


def test_signed_in_as_another_account_is_rejected(db_session, client):
    owner = _user(db_session)
    other = _user(db_session)
    h = {"Authorization": f"Bearer {create_access_token(other.id, token_version=other.token_version)}"}
    r = client.post("/api/v1/auth/verify-email", headers=h,
                    json={"token": create_email_verify_token(owner.id, owner.email)})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "VERIFY_OTHER_ACCOUNT"
    db_session.refresh(owner)
    assert owner.email_verified is False


def test_signed_in_as_the_same_account_works(db_session, client):
    user = _user(db_session)
    h = {"Authorization": f"Bearer {create_access_token(user.id, token_version=user.token_version)}"}
    r = client.post("/api/v1/auth/verify-email", headers=h,
                    json={"token": create_email_verify_token(user.id, user.email)})
    assert r.status_code == 200


@pytest.mark.parametrize("case", ["garbage", "wrong_type", "email_changed", "expired", "inactive"])
def test_bad_tokens_are_rejected(db_session, client, case):
    user = _user(db_session, active=(case != "inactive"))
    tok = create_email_verify_token(user.id, user.email)
    if case == "garbage":
        tok = "not-a-token"
    elif case == "wrong_type":
        tok = jwt.encode({"sub": str(user.id), "email": user.email, "type": "access"},
                         settings.SECRET_KEY, algorithm=ALGORITHM)
    elif case == "email_changed":
        user.email = f"new-{user.email}"
        db_session.commit()
    elif case == "expired":
        from app.core.security import _issued_at
        tok = jwt.encode({"sub": str(user.id), "email": user.email, "type": "email_verify",
                          "exp": _issued_at() - timedelta(minutes=1)}, settings.SECRET_KEY, algorithm=ALGORITHM)
    r = client.post("/api/v1/auth/verify-email", json={"token": tok})
    assert r.status_code == 422, r.text
    db_session.refresh(user)
    assert user.email_verified is False


def test_verify_is_rate_limited_per_ip(db_session, client, monkeypatch):
    if login_guard._redis() is None:
        pytest.skip("throttling needs Redis (fail-open without it)")
    monkeypatch.setattr(settings, "REGISTER_MAX_PER_IP", 2)
    for _ in range(2):
        client.post("/api/v1/auth/verify-email", json={"token": "x"})
    assert client.post("/api/v1/auth/verify-email", json={"token": "x"}).status_code == 429


# ── resend ───────────────────────────────────────────────────────────────────

def test_resend_reply_is_the_same_for_every_address(db_session, client, monkeypatch):
    sent = []
    monkeypatch.setattr("app.domains.identity.api.auth.send_verification_email",
                        lambda email, token: sent.append(email))
    waiting = _user(db_session)
    done = _user(db_session, verified=True)
    replies = [client.post("/api/v1/auth/verify-email/resend", json={"email": e})
               for e in (waiting.email, done.email, "nobody-here@ex.com")]
    assert {r.status_code for r in replies} == {200}
    assert len({r.text for r in replies}) == 1
    assert sent == [waiting.email]


# ── 9.2 ──────────────────────────────────────────────────────────────────────

def test_unverified_login_carries_its_own_code(db_session, client, monkeypatch):
    user = _user(db_session)
    monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL_FOR_LOGIN", True)
    r = client.post("/api/v1/auth/token", json={"email": user.email, "password": PW})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "EMAIL_UNVERIFIED"
    assert "verify" in r.json()["error"]["message"].lower()


def test_wrong_password_never_reveals_unverified(db_session, client, monkeypatch):
    user = _user(db_session)
    monkeypatch.setattr(settings, "REQUIRE_VERIFIED_EMAIL_FOR_LOGIN", True)
    r = client.post("/api/v1/auth/token", json={"email": user.email, "password": "wrong-password-1"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "UNAUTHORIZED"


# ── 9.3 ──────────────────────────────────────────────────────────────────────

class _S:
    def __init__(self, env, host, required):
        self.ENV, self.SMTP_HOST, self.REQUIRE_SMTP_IN_PRODUCTION = env, host, required

    @property
    def is_production(self):
        return self.ENV.lower() in {"production", "prod"}


def test_production_without_smtp_aborts():
    with pytest.raises(StartupConfigError):
        check_smtp(_S("production", "", True))


def test_production_without_smtp_warns_when_flag_off(caplog):
    with caplog.at_level(logging.WARNING):
        check_smtp(_S("production", " ", False))
    assert "SMTP_HOST is not set" in caplog.text


@pytest.mark.parametrize("env,host", [("production", "smtp.example.com"), ("development", ""), ("test", "")])
def test_smtp_gate_passes_otherwise(env, host, caplog):
    with caplog.at_level(logging.WARNING):
        check_smtp(_S(env, host, True))
    assert "SMTP_HOST" not in caplog.text


def test_lifespan_runs_the_gate():
    import inspect
    from app import main
    assert "check_smtp(settings)" in inspect.getsource(main.lifespan)
