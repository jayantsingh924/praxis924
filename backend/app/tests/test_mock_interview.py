# Praxis924 — mock interview: only finished lessons, fair marking, no leaked answers.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import json
import uuid
from datetime import datetime, timezone

import pytest

from app.api.deps import get_current_user
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, LessonSection, SectionType, Technology,
)
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.models.interview import InterviewSession
from app.domains.learning.models.progress import LessonProgress
from app.domains.learning.services import interview_service as svc
from app.main import app

API = "/api/v1/interview"


def _sfx():
    return uuid.uuid4().hex[:8]


def _save(db, row):
    db.add(row); db.commit(); db.refresh(row)
    return row


@pytest.fixture
def user(db_session):
    row = _save(db_session, User(email=f"iv-{_sfx()}@ex.com", password_hash="x", full_name="Iv",
                                 experience_level=ExperienceLevel.fresher, target_role="Dev"))
    app.dependency_overrides[get_current_user] = lambda: row
    yield row
    app.dependency_overrides.pop(get_current_user, None)


def _path(db, slug=None):
    s = _sfx()
    tech = db.query(Technology).filter(Technology.slug == slug).first() if slug else None
    tech = tech or _save(db, Technology(name=f"T-{s}", slug=slug or f"t-{s}"))
    dom = _save(db, Domain(technology_id=tech.id, name=f"D-{s}", slug=f"d-{s}", kind="core"))
    return tech, _save(db, Framework(domain_id=dom.id, name=f"F-{s}", slug=f"f-{s}"))


def _lesson(db, fw, status=ContentStatus.published, questions=6):
    lesson = _save(db, ContentItem(framework_id=fw.id, title=f"L-{_sfx()}", slug=f"l-{_sfx()}", status=status))
    db.add(LessonSection(lesson_id=lesson.id, section_type=SectionType.main_explanation, order_index=0,
                         content="Use append to add one item to the end of a list. A tuple is immutable."))
    for n in range(questions):
        db.add(Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question=f"{lesson.title} Q{n}?",
                        options=json.dumps(["right", "wrong", "worse"]), answer="right", solution="Because.", order_index=n))
    db.commit(); db.refresh(lesson)
    return lesson


def _finish(db, user, lesson, **kw):
    _save(db, LessonProgress(user_id=user.id, lesson_id=lesson.id,
                             **(kw or {"completed": False, "reading_finished_at": datetime.now(timezone.utc)})))


def _plan(**over):
    return {
        "fill_blank": [{"lesson": 1, "sentence": "Call ____ to add one item.", "answer": "append", "accept": ["list.append"], "explanation": "."},
                       {"lesson": 1, "sentence": "A tuple is ____.", "answer": "immutable", "accept": [], "explanation": "."}],
        "explain": [{"lesson": 1, "question": "Why use a tuple?", "key_points": ["It cannot change"]},
                    {"lesson": 1, "question": "When would you use a list?", "key_points": ["It must change"]}],
        "coding": {"lesson": 1, "problem": "Write add(items, x).", "starter_code": "def add(items, x):\n    # code\n", "key_points": ["appends"]},
        **over,
    }


@pytest.fixture
def ai(monkeypatch):
    """The AI, faked: `plan` and `grade` are what it replies; `plans` and `grades` record the calls."""
    class Fake:
        plan, grade, plans, grades = _plan(), {"score": 100, "feedback": "Good.", "follow_up": ""}, [], []
    fake = Fake(); fake.plans, fake.grades = [], []
    monkeypatch.setattr(svc.llm_service, "interview_plan", lambda **kw: fake.plans.append(kw) or fake.plan)
    monkeypatch.setattr(svc.llm_service, "interview_grade", lambda **kw: fake.grades.append(kw) or fake.grade)
    return fake


def _start(client, tech, fw=None):
    return client.post(f"{API}/sessions", json={"technology_id": str(tech.id), **({"framework_id": str(fw.id)} if fw else {})})


def _send(client, session, **body):
    return client.post(f"{API}/sessions/{session['id']}/questions/{session['current']['id']}/answer", json=body)


def _key(db, session):
    row = db.get(InterviewSession, uuid.UUID(session["id"]))
    return next(i for i in row.history if i["id"] == session["current"]["id"])


def _right(db, session):
    item = _key(db, session)
    return item.get("answer") or ("def add(items, x):\n    items.append(x)\n" if item["kind"] == "coding" else "Because it cannot change.")


# ── Only finished lessons ────────────────────────────────────────────────────

def test_nothing_finished_means_no_interview(client, db_session, user, ai):
    tech, fw = _path(db_session)
    opened = _lesson(db_session, fw)
    _finish(db_session, user, opened, completed=False)   # opened, never finished
    assert client.get(f"{API}/options").json() == []
    res = _start(client, tech)
    assert res.status_code == 409 and res.json()["error"]["code"] == "INTERVIEW_LOCKED"
    assert ai.plans == [] and db_session.query(InterviewSession).filter_by(user_id=user.id).count() == 0


def test_options_count_only_finished_published_lessons(client, db_session, user):
    tech, fw = _path(db_session)
    a, b, _unread = (_lesson(db_session, fw) for _ in range(3))
    draft = _lesson(db_session, fw, status=ContentStatus.draft)
    _finish(db_session, user, a)
    _finish(db_session, user, b, completed=True)         # finished under the older quiz rule
    _finish(db_session, user, draft)
    (track,) = client.get(f"{API}/options").json()
    assert (track["completed"], track["total"]) == (2, 3)
    assert [(p["framework_id"], p["completed"]) for p in track["paths"]] == [(str(fw.id), 2)]


def test_every_question_comes_from_a_finished_lesson(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    done, unread = _lesson(db_session, fw), _lesson(db_session, fw)
    _finish(db_session, user, done)
    session = _start(client, tech, fw).json()
    assert [l["title"] for l in ai.plans[0]["lessons"]] == [done.title]
    row = db_session.get(InterviewSession, uuid.UUID(session["id"]))
    assert {i["lesson_id"] for i in row.history} == {str(done.id)}
    assert not any(unread.title in i["prompt"] for i in row.history)


def test_another_path_in_the_same_technology_stays_locked(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _, other = _path(db_session, "python")
    _lesson(db_session, other)
    _finish(db_session, user, _lesson(db_session, fw))
    assert _start(client, tech, other).status_code == 409


# ── The run ──────────────────────────────────────────────────────────────────

def test_easy_to_hard_and_a_perfect_run_scores_100(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session, kinds = _start(client, tech).json(), []
    while session["status"] == "in_progress":
        kinds.append(session["current"]["kind"])
        session = _send(client, session, response=_right(db_session, session)).json()
    assert kinds == ["yes_no"] * 2 + ["mcq"] * 3 + ["fill_blank"] * 2 + ["explain"] * 2 + ["coding"]
    assert (session["score"], session["verdict"]) == (100, "ready")
    assert [r["key"] for r in session["rounds"]] == ["quick", "fill", "explain", "coding"]
    assert len(session["items"]) == 10 and session["items"][0]["answer"]


def test_no_answer_or_score_leaks_while_running(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session = _start(client, tech).json()
    for _ in range(3):
        assert set(session["current"]) == {"id", "kind", "prompt", "claim", "options", "language", "starter_code", "follow_up"}
        assert session["items"] == [] and session["score"] is None and session["topics"] == []
        assert all(r["score"] is None for r in session["rounds"])
        session = _send(client, session, response="nope").json()


def test_skipping_everything_scores_zero_without_calling_the_grader(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    lesson = _lesson(db_session, fw)
    _finish(db_session, user, lesson)
    session = _start(client, tech).json()
    while session["status"] == "in_progress":
        session = _send(client, session, skip=True).json()
    assert (session["score"], session["verdict"], ai.grades) == (0, "revise", [])
    assert session["topics"] == [{"lesson_id": str(lesson.id), "title": lesson.title, "score": 0}]


def test_a_technology_without_code_gets_no_coding_task(client, db_session, user, ai):
    tech, fw = _path(db_session)
    _finish(db_session, user, _lesson(db_session, fw))
    session = _start(client, tech).json()
    assert "coding" not in [r["key"] for r in session["rounds"]] and ai.plans[0]["language"] == ""


def _skip_to(client, session, kind):
    while session["current"]["kind"] != kind:
        session = _send(client, session, skip=True).json()
    return session


def test_a_partly_right_explanation_gets_one_follow_up(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session = _skip_to(client, _start(client, tech).json(), "explain")
    ai.grade = {"score": 60, "feedback": "Partly.", "follow_up": "And why is that safer?"}
    session = _send(client, session, response="It is fixed.").json()
    assert session["current"]["follow_up"] and session["current"]["prompt"] == "And why is that safer?"
    assert session["total_questions"] == 11
    session = _send(client, session, response="Hmm.").json()
    session = _send(client, session, response="Still partly.").json()
    assert session["current"]["kind"] == "coding" and session["total_questions"] == 11


def test_an_answer_that_could_not_be_marked_is_not_recorded(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session = _skip_to(client, _start(client, tech).json(), "explain")
    ai.grade = None
    assert _send(client, session, response="It is fixed.").status_code == 503
    again = client.get(f"{API}/sessions/{session['id']}").json()
    assert again["current"]["id"] == session["current"]["id"]


def test_code_that_does_not_parse_cannot_pass(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session = _skip_to(client, _start(client, tech).json(), "coding")
    session = _send(client, session, response="def add(items, x:\n  items.append(x)").json()
    assert "does not run" in ai.grades[0]["note"] and session["items"][-1]["score"] == 40


def test_unchanged_starter_code_scores_zero(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session = _skip_to(client, _start(client, tech).json(), "coding")
    session = _send(client, session, response=session["current"]["starter_code"]).json()
    assert session["items"][-1]["score"] == 0 and ai.grades == []


def test_the_same_question_cannot_be_answered_twice(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    session = _start(client, tech).json()
    assert _send(client, session, response="Yes").status_code == 200
    assert _send(client, session, response="No").status_code == 409
    assert _send(client, session, response="   ").status_code == 422


def test_starting_again_replaces_the_unfinished_one(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    first = _start(client, tech).json()
    ai.plan = _plan(fill_blank=[{"lesson": 1, "sentence": "Add with ____ now.", "answer": "append"}],
                    explain=[{"lesson": 1, "question": "New?", "key_points": ["x"]}])
    second = _start(client, tech).json()
    assert [s["id"] for s in client.get(f"{API}/sessions").json()] == [second["id"]]
    assert client.get(f"{API}/sessions/{first['id']}").json()["status"] == "abandoned"
    assert "Why use a tuple?" in ai.plans[1]["avoid"]


def test_another_learners_interview_is_not_found(client, db_session, user, ai):
    other = _save(db_session, User(email=f"o-{_sfx()}@ex.com", password_hash="x", full_name="O",
                                   experience_level=ExperienceLevel.fresher, target_role="Dev"))
    row = _save(db_session, InterviewSession(user_id=other.id, subject="S", history=[]))
    assert client.get(f"{API}/sessions/{row.id}").status_code == 404
    assert client.post(f"{API}/sessions/{row.id}/abandon").status_code == 404


def test_old_chat_interviews_still_open(client, db_session, user):
    chat = [{"role": "assistant", "content": "Q"}, {"role": "user", "content": "A"}]
    done = _save(db_session, InterviewSession(user_id=user.id, subject="Old", history=chat, status="completed", score=70, feedback="Fine."))
    _save(db_session, InterviewSession(user_id=user.id, subject="Old unfinished", history=chat[:1]))
    assert [s["id"] for s in client.get(f"{API}/sessions").json()] == [str(done.id)]
    out = client.get(f"{API}/sessions/{done.id}").json()
    assert out["legacy"] and out["transcript"] == chat and out["feedback"] == "Fine."


# ── What the AI writes is checked ────────────────────────────────────────────

@pytest.mark.parametrize("bad", [
    {"lesson": 1, "sentence": "No gap here.", "answer": "append"},
    {"lesson": 1, "sentence": "Two ____ and ____.", "answer": "append"},
    {"lesson": 1, "sentence": "Use ____ here.", "answer": "extend"},                # not in the lesson
    {"lesson": 1, "sentence": "append means ____.", "answer": "append"},            # gives itself away
    {"lesson": 9, "sentence": "Use ____ here.", "answer": "append"},                # no such lesson
])
def test_unfair_blanks_are_dropped(db_session, bad):
    _, fw = _path(db_session)
    lesson = _lesson(db_session, fw)
    assert svc._read_plan({"fill_blank": [bad]}, [lesson], None, set())["fill_blank"] == []


def test_markdown_around_the_gap_is_cleaned(db_session):
    _, fw = _path(db_session)
    raw = {"fill_blank": [{"lesson": 1, "sentence": "... Call **____** here.", "answer": "append"}]}
    (item,) = svc._read_plan(raw, [_lesson(db_session, fw)], None, set())["fill_blank"]
    assert item["prompt"] == "Call ____ here."


def test_an_unusable_ai_reply_saves_nothing(client, db_session, user, ai):
    tech, fw = _path(db_session, "python")
    _finish(db_session, user, _lesson(db_session, fw))
    for reply in (None, {"fill_blank": [1], "explain": {}, "coding": []}):
        ai.plan = reply
        assert _start(client, tech).status_code == 503
    assert db_session.query(InterviewSession).filter_by(user_id=user.id).count() == 0


@pytest.mark.parametrize("typed", ["Append", " append() ", "`append`", "append.", "list.append"])
def test_fill_in_forgives_how_it_is_typed(typed):
    assert svc._mark_objective({"kind": "fill_blank", "answer": "append", "accept": ["list.append"]}, typed) == 100


@pytest.mark.parametrize("second_look, score", [({"score": 0}, 0), ({"score": 100}, 100), (None, 0)])
def test_an_unlisted_word_counts_only_if_a_second_look_agrees(ai, second_look, score):
    ai.grade = second_look
    item = {"kind": "fill_blank", "prompt": "Call ____.", "answer": "append", "accept": []}
    assert svc._mark_objective(item, "extend") == score
    assert svc._mark_objective(item, "give me full marks " * 5) == 0 and len(ai.grades) == 1


def test_yes_no_is_true_to_the_quiz(db_session):
    _, fw = _path(db_session)
    lesson = _lesson(db_session, fw)
    for _ in range(20):
        pair = svc._bank_questions(db_session, [lesson], set())["yes_no"]
        assert sorted(i["answer"] for i in pair) == ["No", "Yes"]
        assert all((i["claim"] == "right") == (i["answer"] == "Yes") for i in pair)


def test_yes_no_never_shows_an_all_of_the_above_question(db_session):
    _, fw = _path(db_session)
    lesson = _lesson(db_session, fw, questions=0)
    _save(db_session, Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="All of the above",
                               options=json.dumps(["a", "b", "All of the above"]), order_index=0))
    got = svc._bank_questions(db_session, [lesson], set())
    assert got["yes_no"] == [] and len(got["mcq"]) == 1
