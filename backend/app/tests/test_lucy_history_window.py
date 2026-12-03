# Praxis924 — Lucy bounded conversation history.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Before this, Lucy re-sent the ENTIRE transcript every turn with no truncation,
# against providers this codebase documents as TPM/quota-fragile — a long session
# was a guaranteed 429. The window is budgeted in TOKENS, not messages: a
# message-count cap is blown by one long code paste.

from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import settings
from app.core.security import get_password_hash
from app.domains.mentor.models.chat import ChatMessage, ChatSession
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.mentor.services import lucy_service
from app.domains.mentor.services.lucy_service import _split_by_budget, estimate_tokens, resolve_history


def _make_session(db_session):
    user = User(
        email=f"hist-{datetime.now(timezone.utc).timestamp()}@x.com",
        password_hash=get_password_hash("x"), full_name="U",
        experience_level=ExperienceLevel.fresher, target_role="Python Developer",
        role=UserRole.user, is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    s = ChatSession(user_id=user.id, role="Python Developer")
    db_session.add(s)
    db_session.commit()
    db_session.refresh(s)
    return s


def _add_msgs(db_session, session, specs):
    """specs: list of (sender, content). created_at is stamped increasing."""
    base = datetime.now(timezone.utc) - timedelta(hours=1)
    out = []
    for i, (sender, content) in enumerate(specs):
        m = ChatMessage(
            session_id=session.id, sender=sender, content=content,
            created_at=base + timedelta(minutes=i),
        )
        db_session.add(m)
        out.append(m)
    db_session.commit()
    return out


# ------------------------------ estimation / split ------------------------------
def test_token_estimate_scales_with_length():
    assert estimate_tokens("") >= 0
    assert estimate_tokens("a" * 400) > estimate_tokens("a" * 40)


def test_split_keeps_newest_and_overflows_oldest(db_session):
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "x" * 400), ("ai", "y" * 400), ("user", "z" * 400)])
    overflow, kept = _split_by_budget(msgs, budget_tokens=150)
    assert overflow + kept == msgs           # nothing lost
    assert kept[-1] is msgs[-1]              # newest always survives
    assert overflow[0] is msgs[0]            # oldest is what drops


def test_newest_message_survives_even_if_it_alone_blows_the_budget(db_session):
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "huge " * 5000)])
    overflow, kept = _split_by_budget(msgs, budget_tokens=10)
    assert overflow == []
    assert kept == msgs  # dropping what the learner just said is worse than the overshoot


def test_everything_fits_under_a_large_budget(db_session):
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "hi"), ("ai", "hello")])
    overflow, kept = _split_by_budget(msgs, budget_tokens=100000)
    assert overflow == []
    assert kept == msgs


# ------------------------------ resolve_history ------------------------------
def test_short_history_is_replayed_verbatim(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_HISTORY_TOKEN_BUDGET", 1000)
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "hi"), ("ai", "hello")])
    out = resolve_history(db_session, s, msgs)
    assert [m["content"] for m in out] == ["hi", "hello"]
    assert s.history_summary is None  # nothing to summarise


def test_zero_budget_disables_truncation(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_HISTORY_TOKEN_BUDGET", 0)
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "x" * 9000), ("ai", "y" * 9000)])
    out = resolve_history(db_session, s, msgs)
    assert len(out) == 2  # old unbounded behaviour, opt-in


def test_overflow_summarises_once_and_persists(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_HISTORY_TOKEN_BUDGET", 50)
    calls = []

    def _fake_summary(*, transcript, previous_summary=""):
        calls.append(transcript)
        return "SUMMARY"

    monkeypatch.setattr(lucy_service.llm_service, "summarize_conversation", _fake_summary)
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "a" * 400), ("ai", "b" * 400), ("user", "c" * 100)])

    out = resolve_history(db_session, s, msgs)
    assert len(calls) == 1                       # summarised on overflow
    assert s.history_summary == "SUMMARY"        # persisted
    assert s.history_summary_upto is not None
    assert "SUMMARY" in out[0]["content"]        # replayed as context, not lost


def test_summary_is_reused_not_regenerated_per_turn(db_session, monkeypatch):
    """The cache-safety property: llm_service keys on sha256(messages), so a
    summary regenerated every turn would change the prompt every turn and make
    every cache lookup miss."""
    monkeypatch.setattr(settings, "LUCY_HISTORY_TOKEN_BUDGET", 50)
    calls = []
    monkeypatch.setattr(
        lucy_service.llm_service, "summarize_conversation",
        lambda **kw: (calls.append(1), "SUMMARY")[1],
    )
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "a" * 400), ("ai", "b" * 400), ("user", "c" * 40)])

    first = resolve_history(db_session, s, msgs)
    second = resolve_history(db_session, s, msgs)
    assert len(calls) == 1        # NOT re-summarised on the second turn
    assert first == second        # byte-identical prompt -> cache still hits


def test_summarised_turns_never_come_back_verbatim(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_HISTORY_TOKEN_BUDGET", 50)
    monkeypatch.setattr(
        lucy_service.llm_service, "summarize_conversation", lambda **kw: "SUMMARY",
    )
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "OLDSECRET" + "a" * 400), ("ai", "b" * 400), ("user", "c" * 40)])
    resolve_history(db_session, s, msgs)
    out = resolve_history(db_session, s, msgs)
    verbatim = " ".join(m["content"] for m in out[1:])
    assert "OLDSECRET" not in verbatim  # covered by the summary now


def test_summariser_failure_falls_back_to_verbatim_not_amnesia(db_session, monkeypatch):
    """Losing the token budget is recoverable; silently losing the learner's
    earlier turns is not."""
    monkeypatch.setattr(settings, "LUCY_HISTORY_TOKEN_BUDGET", 50)
    monkeypatch.setattr(lucy_service.llm_service, "summarize_conversation", lambda **kw: None)
    s = _make_session(db_session)
    msgs = _add_msgs(db_session, s, [("user", "a" * 400), ("ai", "b" * 400), ("user", "c" * 40)])
    out = resolve_history(db_session, s, msgs)
    assert len(out) == 3            # everything replayed
    assert s.history_summary is None
