# Praxis924 — Lucy per-learner daily usage limits.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The two properties that matter most here are the ones that bite in production:
#   * a refusal must cost NO LLM call (otherwise the limit protects nothing), and
#   * the counter must FAIL OPEN — Redis is a cache, not a system of record, and a
#     Redis blip must not take Lucy down to enforce a soft quota.

from uuid import uuid4

import pytest

from app.core.config import settings
from app.core.security import get_password_hash
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.mentor.services import lucy_usage


class _FakeRedis:
    """Minimal in-memory stand-in. `broken=True` makes every op raise, which is
    how we assert the fail-open posture without a real Redis outage."""

    def __init__(self, broken=False):
        self.store = {}
        self.broken = broken
        self.expires = {}

    def _boom(self):
        if self.broken:
            raise ConnectionError("redis is down")

    def get(self, k):
        self._boom()
        return self.store.get(k)

    def incr(self, k):
        self._boom()
        self.store[k] = int(self.store.get(k, 0)) + 1
        return self.store[k]

    def expire(self, k, ttl):
        self._boom()
        self.expires[k] = ttl
        return True

    def pipeline(self):
        return _FakePipe(self)


class _FakePipe:
    def __init__(self, r):
        self.r, self.ops = r, []

    def incr(self, k):
        self.ops.append(("incr", k))
        return self

    def expire(self, k, ttl):
        self.ops.append(("expire", k, ttl))
        return self

    def execute(self):
        self.r._boom()
        for op in self.ops:
            if op[0] == "incr":
                self.r.store[op[1]] = int(self.r.store.get(op[1], 0)) + 1
            else:
                self.r.expires[op[1]] = op[2]
        return []


@pytest.fixture
def fake_redis(monkeypatch):
    r = _FakeRedis()
    monkeypatch.setattr(lucy_usage, "_redis", lambda: r)
    return r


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


# ------------------------------ counter unit ------------------------------
def test_under_the_limit_is_not_exhausted(fake_redis, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 3)
    uid = uuid4()
    lucy_usage.record_turn(uid)
    assert lucy_usage.usage_today(uid) == 1
    assert lucy_usage.is_exhausted(uid) is False


def test_at_the_limit_is_exhausted(fake_redis, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 2)
    uid = uuid4()
    lucy_usage.record_turn(uid)
    lucy_usage.record_turn(uid)
    assert lucy_usage.is_exhausted(uid) is True


def test_limit_is_per_learner(fake_redis, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 1)
    a, b = uuid4(), uuid4()
    lucy_usage.record_turn(a)
    assert lucy_usage.is_exhausted(a) is True
    assert lucy_usage.is_exhausted(b) is False  # A's exhaustion must not block B


def test_zero_limit_disables_enforcement(fake_redis, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 0)
    uid = uuid4()
    for _ in range(20):
        lucy_usage.record_turn(uid)
    assert lucy_usage.is_exhausted(uid) is False


def test_counter_key_expires_so_it_self_cleans(fake_redis, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 5)
    uid = uuid4()
    lucy_usage.record_turn(uid)
    assert any(ttl > 0 for ttl in fake_redis.expires.values())


# ------------------------------ FAIL-OPEN ------------------------------
def test_redis_down_allows_the_turn(monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 1)
    monkeypatch.setattr(lucy_usage, "_redis", lambda: _FakeRedis(broken=True))
    # Every read raises internally; the learner must still be served.
    assert lucy_usage.is_exhausted(uuid4()) is False


def test_redis_absent_allows_the_turn(monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 1)
    monkeypatch.setattr(lucy_usage, "_redis", lambda: None)
    assert lucy_usage.is_exhausted(uuid4()) is False


def test_record_turn_never_raises_when_redis_is_down(monkeypatch):
    monkeypatch.setattr(lucy_usage, "_redis", lambda: _FakeRedis(broken=True))
    lucy_usage.record_turn(uuid4())  # must not raise — a counter write can't fail a served turn


# ------------------------------ route enforcement ------------------------------
def test_exhausted_learner_gets_429_with_a_machine_readable_code(client, db_session, monkeypatch):
    user = _make_user(db_session, email="limit-hit@x.com")
    headers = _login_headers(client, "limit-hit@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers).json()["id"]

    monkeypatch.setattr(lucy_usage, "is_exhausted", lambda _uid: True)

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

    monkeypatch.setattr(lucy_usage, "is_exhausted", lambda _uid: True)
    resp = client.post(f"/api/v1/chat/sessions/{sid}/message/stream", json={"content": "hi"}, headers=headers)
    assert resp.status_code == 429
    # The refusal must precede build_stream_messages, which commits the user turn.
    msgs = client.get(f"/api/v1/chat/sessions/{sid}", headers=headers).json()["messages"]
    assert msgs == []


def test_a_learner_under_the_limit_is_served(client, db_session, monkeypatch):
    _make_user(db_session, email="limit-ok@x.com")
    headers = _login_headers(client, "limit-ok@x.com")
    sid = client.post("/api/v1/chat/sessions", json={"role": "Python Developer"}, headers=headers).json()["id"]
    monkeypatch.setattr(lucy_usage, "is_exhausted", lambda _uid: False)
    monkeypatch.setattr(lucy_usage, "record_turn", lambda _uid: None)
    resp = client.post(f"/api/v1/chat/sessions/{sid}/message", json={"content": "hi"}, headers=headers)
    assert resp.status_code == 200
