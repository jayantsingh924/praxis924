# Praxis924 — Lucy's LangGraph turn: tool loop, call budget, and scoping.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The graph exists for exactly one reason (design.md Decision 1): call a tool,
# observe, decide again. Everything asserted here is about that cycle staying
# safe — bounded in cost, and unable to read another learner's rows.

from types import SimpleNamespace

import pytest

from app.tests._factory import core_domain
from langchain_core.messages import AIMessage, AIMessageChunk

from app.core.config import settings
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.prompts.chat_templates import TOOL_MARKER, build_tool_instruction
from app.domains.mentor.services.lucy_graph import parse_tool_request, run_turn, stream_turn
from app.domains.mentor.services.lucy_tools import build_tools


class _ScriptedLLM:
    """A Runnable stand-in that replays scripted replies and counts calls."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def invoke(self, messages, **kw):
        self.calls += 1
        text = self.replies.pop(0) if self.replies else "fallback answer"
        return AIMessage(content=text)

    def stream(self, messages, **kw):
        self.calls += 1
        text = self.replies.pop(0) if self.replies else "fallback answer"
        for ch in [text[i:i + 3] for i in range(0, len(text), 3)]:
            yield AIMessageChunk(content=ch)


def _make_user(db_session, *, email, track=None):
    u = User(
        email=email, password_hash=get_password_hash("x"), full_name="U",
        experience_level=ExperienceLevel.fresher, target_role="Python Developer",
        role=UserRole.user, is_active=True, learning_track=track,
    )
    db_session.add(u)
    db_session.commit()
    db_session.refresh(u)
    return u


def _make_lesson(db_session, *, slug):
    t = Technology(name=f"T{slug}", slug=f"t-{slug}")
    db_session.add(t)
    db_session.commit()
    f = Framework(domain_id=core_domain(db_session, t).id, name=f"F{slug}", slug=f"f-{slug}")
    db_session.add(f)
    db_session.commit()
    l = ContentItem(framework_id=f.id, title=f"Lesson {slug}", slug=slug, status=ContentStatus.published)
    db_session.add(l)
    db_session.commit()
    db_session.refresh(l)
    return l


# ---------------------------- tool-request parsing ----------------------------
def test_parses_a_tool_request():
    assert parse_tool_request(f'{TOOL_MARKER}{{"tool": "current_progress", "args": {{}}}}') == (
        "current_progress", {},
    )


def test_prose_is_not_a_tool_request():
    assert parse_tool_request("A decorator wraps a function.") is None


def test_malformed_json_degrades_to_prose_rather_than_erroring():
    """A mangled brace must cost us the tool, not the turn."""
    assert parse_tool_request(f'{TOOL_MARKER}{{"tool": "x", "args": {{') is None


def test_tool_instruction_lists_the_tools_and_the_marker(db_session):
    u = _make_user(db_session, email="g-instr@x.com")
    text = build_tool_instruction(build_tools(db_session, u))
    assert TOOL_MARKER in text
    for name in ("search_curriculum", "recent_mistakes", "find_practice_exercise", "current_progress"):
        assert name in text


# ---------------------------- the loop ----------------------------
def test_a_simple_question_costs_exactly_one_call(db_session):
    """The spec's headline: no tool, one hop. A separate 'decide' call would have
    doubled the quota cost of every message."""
    u = _make_user(db_session, email="g-simple@x.com")
    llm = _ScriptedLLM(["A decorator wraps a function."])
    reply, used = run_turn(build_tools(db_session, u), [{"role": "user", "content": "hi"}], runnable=llm)
    assert reply == "A decorator wraps a function."
    assert used == []
    assert llm.calls == 1


def test_a_tool_turn_runs_the_cycle_and_then_answers(db_session):
    u = _make_user(db_session, email="g-tool@x.com", track="python")
    llm = _ScriptedLLM([
        f'{TOOL_MARKER}{{"tool": "current_progress", "args": {{}}}}',
        "You're on lesson 1 — nice pace.",
    ])
    reply, used = run_turn(build_tools(db_session, u), [{"role": "user", "content": "where am i?"}], runnable=llm)
    assert reply == "You're on lesson 1 — nice pace."
    assert used == ["current_progress"]
    assert llm.calls == 2   # request + answer


def test_the_marker_never_reaches_the_learner(db_session):
    u = _make_user(db_session, email="g-leak@x.com")
    llm = _ScriptedLLM([
        f'{TOOL_MARKER}{{"tool": "current_progress", "args": {{}}}}',
        "Here's your progress.",
    ])
    reply, _ = run_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm)
    assert TOOL_MARKER not in reply


def test_an_unknown_tool_degrades_instead_of_failing_the_turn(db_session):
    u = _make_user(db_session, email="g-unknown@x.com")
    llm = _ScriptedLLM([
        f'{TOOL_MARKER}{{"tool": "definitely_not_a_tool", "args": {{}}}}',
        "Answered anyway.",
    ])
    reply, _ = run_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm)
    assert reply == "Answered anyway."


# ---------------------------- the budget ----------------------------
def test_the_call_budget_stops_a_tool_happy_turn(db_session, monkeypatch):
    """Without this cap one turn can burn a free tier's minute quota and take
    chat down for every learner, not just this one."""
    monkeypatch.setattr(settings, "LUCY_MAX_LLM_CALLS_PER_TURN", 3)
    u = _make_user(db_session, email="g-budget@x.com")
    # A model stuck in a loop: always asks for another tool.
    llm = _ScriptedLLM([f'{TOOL_MARKER}{{"tool": "current_progress", "args": {{}}}}'] * 10)
    reply, _ = run_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm)
    assert llm.calls <= 4        # 3 in the loop + the one forced answer
    assert TOOL_MARKER not in reply   # and the learner still never sees the marker


def test_budget_exhaustion_still_returns_something_readable(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LUCY_MAX_LLM_CALLS_PER_TURN", 1)
    u = _make_user(db_session, email="g-budget2@x.com")
    llm = _ScriptedLLM([
        f'{TOOL_MARKER}{{"tool": "current_progress", "args": {{}}}}',
        "Best effort answer.",
    ])
    reply, _ = run_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm)
    assert reply == "Best effort answer."


# ---------------------------- streaming ----------------------------
def test_streaming_a_plain_answer_yields_the_whole_text(db_session):
    u = _make_user(db_session, email="g-stream@x.com")
    llm = _ScriptedLLM(["A decorator wraps a function and returns a new one."])
    out = "".join(stream_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm))
    assert out == "A decorator wraps a function and returns a new one."


def test_streaming_never_leaks_the_marker_to_the_learner(db_session):
    """Tool requests arrive as streamed TEXT. Buffering just the marker's length
    is enough to tell a request from prose — and the learner must never see it."""
    u = _make_user(db_session, email="g-stream2@x.com", track="python")
    llm = _ScriptedLLM([
        f'{TOOL_MARKER}{{"tool": "current_progress", "args": {{}}}}',
        "You're doing fine.",
    ])
    out = "".join(stream_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm))
    assert TOOL_MARKER not in out
    assert out == "You're doing fine."


def test_streaming_a_reply_shorter_than_the_marker_still_emits_it(db_session):
    u = _make_user(db_session, email="g-stream3@x.com")
    llm = _ScriptedLLM(["Yes"])
    out = "".join(stream_turn(build_tools(db_session, u), [{"role": "user", "content": "x"}], runnable=llm))
    assert out == "Yes"


# ---------------------------- scoping (the security property) ----------------------------
def test_a_tool_cannot_read_another_learners_mistakes(db_session):
    """The learner is bound into the closure, never a tool argument — so there is
    no id for the model (or an injected instruction) to change."""
    a = _make_user(db_session, email="g-a@x.com")
    b = _make_user(db_session, email="g-b@x.com")
    lesson = _make_lesson(db_session, slug="scoped")
    ex = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
        question="B's question", answer="42", order_index=0,
    )
    db_session.add(ex)
    db_session.commit()
    db_session.add(ExerciseAttempt(
        user_id=b.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=False, answer="B's answer",
    ))
    db_session.commit()

    tools = {t.name: t for t in build_tools(db_session, a)}
    got = tools["recent_mistakes"].invoke({})
    assert got == []   # A sees nothing of B's

    tools_b = {t.name: t for t in build_tools(db_session, b)}
    assert len(tools_b["recent_mistakes"].invoke({})) == 1   # B sees their own


def test_no_tool_signature_exposes_a_user_id(db_session):
    """If a tool took a user_id, the MODEL would choose it — turning prompt
    injection into cross-learner data access."""
    u = _make_user(db_session, email="g-sig@x.com")
    for t in build_tools(db_session, u):
        schema = t.args_schema.model_json_schema()
        fields = set(schema.get("properties", {}))
        assert not (fields & {"user_id", "learner_id", "email"}), f"{t.name} exposes an identity arg"


def test_tools_are_read_only(db_session):
    """No tool may create, update or delete anything."""
    u = _make_user(db_session, email="g-ro@x.com", track="python")
    lesson = _make_lesson(db_session, slug="ro")
    db_session.add(LessonProgress(user_id=u.id, lesson_id=lesson.id, completed=False))
    db_session.commit()
    before = (
        db_session.query(ContentItem).count(),
        db_session.query(Exercise).count(),
        db_session.query(LessonProgress).count(),
        db_session.query(ExerciseAttempt).count(),
    )
    for t in build_tools(db_session, u):
        try:
            t.invoke({} if t.name != "search_curriculum" else {"query": "lesson"})
        except Exception:
            pass
    after = (
        db_session.query(ContentItem).count(),
        db_session.query(Exercise).count(),
        db_session.query(LessonProgress).count(),
        db_session.query(ExerciseAttempt).count(),
    )
    assert before == after


def test_practice_exercise_is_selected_not_authored(db_session):
    u = _make_user(db_session, email="g-practice@x.com", track="python")
    lesson = _make_lesson(db_session, slug="prac")
    ex = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Real one", answer="a", order_index=0,
    )
    db_session.add(ex)
    db_session.add(LessonProgress(user_id=u.id, lesson_id=lesson.id, completed=False))
    db_session.commit()
    count_before = db_session.query(Exercise).count()

    tools = {t.name: t for t in build_tools(db_session, u)}
    got = tools["find_practice_exercise"].invoke({})
    assert got["id"] == str(ex.id)          # an existing row
    assert db_session.query(Exercise).count() == count_before   # nothing authored


def test_search_curriculum_only_returns_published_lessons(db_session):
    u = _make_user(db_session, email="g-search@x.com")
    lesson = _make_lesson(db_session, slug="draftcheck")
    lesson.status = ContentStatus.draft
    db_session.add(lesson)
    db_session.commit()
    tools = {t.name: t for t in build_tools(db_session, u)}
    assert tools["search_curriculum"].invoke({"query": "draftcheck"}) == []
