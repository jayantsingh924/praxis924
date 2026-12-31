# Praxis924 — the AI allowance and the explanation lock, against a real Redis.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
# Every test uses new ids, so nothing already in Redis is read or changed.
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import redis

from app.core.config import settings
from app.domains.curriculum.services.explain_blocks import split_blocks
from app.domains.mentor.services import explanation_service as ex, lucy_usage

pytestmark = pytest.mark.integration

URL = os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:6379/15")
BLOCK = split_blocks("### A heading\n" + "Some lesson text that is long enough to explain. " * 8)[0]


@pytest.fixture(autouse=True)
def client(monkeypatch):
    client = redis.from_url(URL, socket_connect_timeout=1)
    try:
        client.ping()
    except redis.RedisError:
        pytest.skip("Redis is not reachable")
    monkeypatch.setattr(lucy_usage, "redis_client", lambda: client)
    monkeypatch.setattr(ex, "REVIEWED_MODELS", dict.fromkeys(("simpler", "analogy", "example"), "m"))
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 3)
    monkeypatch.setattr(settings, "LUCY_PER_MINUTE_LIMIT", 100)
    return client


def take(user):
    try:
        return lucy_usage.reserve(user, fail_open=False)
    except lucy_usage.LimitReached as exc:
        return exc.code


def ask(lesson_id, user, style="simpler"):
    return ex.explain(lesson_id=lesson_id, title="T", section_text=BLOCK.text, block=BLOCK, style=style, language="en",
                      reserve=lambda: lucy_usage.reserve(user, fail_open=False))


def model(monkeypatch, run):
    monkeypatch.setattr(ex.llm_service, "_chat", lambda *a, **k: run())


# ── The allowance ─────────────────────────────────────────────────────────────

def test_with_one_place_left_only_one_of_many_gets_it():
    user = uuid4()
    take(user).commit()
    take(user).commit()
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda _: take(user), range(8)))
    assert got.count(lucy_usage.LIMIT_ERROR_CODE) == 7


def test_released_and_settled_places():
    user = uuid4()
    for _ in range(5):
        take(user).release()
    hold = take(user)
    hold.commit()
    hold.commit()
    hold.release()
    assert lucy_usage.usage_today(user) == 1


def test_a_place_left_by_a_crash_comes_back(monkeypatch):
    user = uuid4()
    monkeypatch.setattr(lucy_usage, "HOLD_SECONDS", 1)
    for _ in range(3):
        take(user)   # never settled
    assert take(user) == lucy_usage.LIMIT_ERROR_CODE
    time.sleep(1.1)
    assert take(user) != lucy_usage.LIMIT_ERROR_CODE


def test_the_minute_limit_is_shared_and_exact(monkeypatch):
    monkeypatch.setattr(settings, "LUCY_DAILY_TURN_LIMIT", 0)
    monkeypatch.setattr(settings, "LUCY_PER_MINUTE_LIMIT", 4)
    monkeypatch.setattr(lucy_usage.time, "time", lambda: 1_900_000_000.0)   # stay inside one minute
    user = uuid4()
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda _: take(user), range(10)))
    assert got.count(lucy_usage.RATE_ERROR_CODE) == 6


# ── The lock ──────────────────────────────────────────────────────────────────

def test_many_askers_cause_one_call_and_share_the_answer(monkeypatch):
    lesson, calls = uuid4(), []

    def slow():
        calls.append(1)
        time.sleep(0.4)
        return "One answer."
    model(monkeypatch, slow)
    users = [uuid4() for _ in range(20)]
    with ThreadPoolExecutor(20) as pool:
        got = list(pool.map(lambda u: ask(lesson, u), users))
    assert len(calls) == 1
    # Whoever came after the answer was saved got it; the others were told to ask again.
    assert all(a == ex.PENDING or a["text"] == "One answer." for a in got)
    assert ex.PENDING in got
    assert ask(lesson, users[0])["text"] == "One answer."
    assert sum(lucy_usage.usage_today(u) for u in users) == 1   # only the one who caused it


def test_the_lock_outlives_a_run_longer_than_itself(monkeypatch):
    monkeypatch.setattr(ex, "LOCK_SECONDS", 1)
    monkeypatch.setattr(ex, "RENEW_SECONDS", 0.3)
    lesson, calls = uuid4(), []
    model(monkeypatch, lambda: (calls.append(1), time.sleep(2.2), "Slow answer.")[-1])
    run = threading.Thread(target=ask, args=(lesson, uuid4()))
    run.start()
    time.sleep(1.8)
    assert ask(lesson, uuid4()) == ex.PENDING
    run.join()
    assert ask(lesson, uuid4())["text"] == "Slow answer." and len(calls) == 1


def test_a_removed_answer_is_not_brought_back_by_a_run_under_way(monkeypatch):
    lesson, user, started, go = uuid4(), uuid4(), threading.Event(), threading.Event()

    def old():
        started.set()
        go.wait(5)
        return "Old and wrong."
    model(monkeypatch, old)
    with ThreadPoolExecutor(1) as pool:
        run = pool.submit(ask, lesson, user)
        started.wait(5)
        ex.remove(lesson, BLOCK.id, "simpler", "en")
        model(monkeypatch, lambda: "New and right.")
        assert ask(lesson, uuid4())["text"] == "New and right."
        go.set()
        assert run.result() == ex.PENDING
    assert ask(lesson, user)["text"] == "New and right."
    assert lucy_usage.usage_today(user) == 0


def test_removing_one_answer_leaves_the_others(monkeypatch):
    lesson, user = uuid4(), uuid4()
    model(monkeypatch, lambda: "Fine.")
    ask(lesson, user), ask(lesson, user, "analogy")
    ex.remove(lesson, BLOCK.id, "simpler", "en")
    assert ex.saved_answer(lesson, BLOCK.id, "simpler", "en") is None
    assert ex.saved_answer(lesson, BLOCK.id, "analogy", "en")["text"] == "Fine."


def test_a_failed_run_saves_nothing_costs_nothing_and_unlocks(monkeypatch):
    lesson, user = uuid4(), uuid4()
    model(monkeypatch, lambda: None)
    with pytest.raises(ex.ExplanationUnavailable):
        ask(lesson, user)
    assert lucy_usage.usage_today(user) == 0
    model(monkeypatch, lambda: "Works now.")
    assert ask(lesson, user)["text"] == "Works now."


def test_a_learner_with_no_turns_left_can_still_read_a_saved_answer(monkeypatch):
    lesson, user = uuid4(), uuid4()
    model(monkeypatch, lambda: "Saved.")
    ask(lesson, uuid4())
    for _ in range(3):
        take(user).commit()
    assert ask(lesson, user)["text"] == "Saved."
    with pytest.raises(lucy_usage.LimitReached):
        ask(lesson, user, "example")
    # The refusal must not leave the lock behind for everyone else.
    assert ask(lesson, uuid4(), "example")["text"] == "Saved."
