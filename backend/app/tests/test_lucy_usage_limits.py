# Praxis924 — Lucy per-learner daily usage limits.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The two properties that matter most here are the ones that bite in production:
#   * a refusal must cost NO LLM call (otherwise the limit protects nothing), and
#   * chat must FAIL OPEN — Redis is a cache, not a system of record, and a Redis blip must
#     not take Lucy down to enforce a soft quota.
# Counting itself is one atomic script in Redis: test_explain_redis_integration.py.

from uuid import uuid4

import pytest

from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.mentor.services import lucy_usage


def _refuse(_uid, *, fail_open):
    raise lucy_usage.LimitReached(lucy_usage.LIMIT_ERROR_CODE, 50)


def _make_user(db_session, *, email):
    user = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="U", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.user, is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ------------------------------ Redis down ------------------------------
class _BrokenRedis:
    def __getattr__(self, _name):
        def boom(*_a, **_k):
            raise ConnectionError("redis is down")
        return boom


@pytest.mark.parametrize("client", [None, _BrokenRedis()])
def test_redis_down_serves_chat_and_stops_the_rest(monkeypatch, client):
    monkeypatch.setattr(lucy_usage, "redis_client", lambda: client)
    hold = lucy_usage.reserve(uuid4(), fail_open=True)
    hold.commit()   # must not raise — a counter write can't fail a served turn
    with pytest.raises(lucy_usage.UsageUnavailable):
        lucy_usage.reserve(uuid4(), fail_open=False)


# ------------------------------ route enforcement ------------------------------
def test_exhausted_learner_gets_429_with_a_machine_readable_code(client, db_session, monkeypatch):
    user = _make_user(db_session, email="limit-hit@x.com")
    headers = _login_headers(client, "limit-hit@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers).json()["id"]

    monkeypatch.setattr(lucy_usage, "reserve", _refuse)

    def _fail_if_called(*a, **kw):
        raise AssertionError("a refused turn must make NO LLM call")

    monkeypatch.setattr(lucy_service_module := __import__(
        "app.domains.mentor.services.lucy_service", fromlist=["send_message"]), "send_message", _fail_if_called)

    resp = client.post(f"/api/v1/chat/sessions/{sid}/message", json={"content": "hi"}, headers=headers)
    assert resp.status_code == 429
    detail = resp.json()["detail"]
    assert detail["code"] == lucy_usage.LIMIT_ERROR_CODE  # distinguishable from a crash


def test_refused_streaming_turn_leaves_no_user_message(client, db_session, monkeypatch):
    _make_user(db_session, email="limit-stream@x.com")
    headers = _login_headers(client, "limit-stream@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers).json()["id"]

    monkeypatch.setattr(lucy_usage, "reserve", _refuse)
    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=headers)
    assert resp.status_code == 429
    # The refusal must precede build_stream_messages, which commits the user turn.
    msgs = client.get(f"/api/v1/chat/sessions/{sid}", headers=headers).json()["messages"]
    assert msgs == []


def test_a_learner_under_the_limit_is_served(client, db_session, monkeypatch):
    _make_user(db_session, email="limit-ok@x.com")
    headers = _login_headers(client, "limit-ok@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers).json()["id"]
    resp = client.post(f"/api/v1/chat/sessions/{sid}/message", json={"content": "hi"}, headers=headers)
    assert resp.status_code == 200
