# Praxis924 — quiz answers are marked by the server, and the lesson score is the first try.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.api.deps import get_current_user
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology,
)
from app.domains.curriculum.services.content_localization import correct_option_index
from app.domains.curriculum.services.exercise_content_hash import content_hash
from app.domains.curriculum.services.exercise_revisions import get_or_create_revision
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.learning.services import answer_marking
from app.main import app


def _save(db, row):
    db.add(row); db.commit(); db.refresh(row)
    return row


@pytest.fixture
def user(db_session):
    return _save(db_session, User(
        email=f"r-{uuid.uuid4().hex[:8]}@praxis-dev.com", password_hash="x", full_name="L",
        experience_level=ExperienceLevel.fresher, target_role="Dev"))


@pytest.fixture
def lesson(db_session):
    s = uuid.uuid4().hex[:8]
    tech = _save(db_session, Technology(name=f"T-{s}", slug=f"t-{s}"))
    domain = _save(db_session, Domain(technology_id=tech.id, name="Core", slug=f"c-{s}", kind="core"))
    path = _save(db_session, Framework(domain_id=domain.id, name="B", slug=f"b-{s}"))
    row = _save(db_session, ContentItem(framework_id=path.id, title="L", slug=f"l-{s}", status=ContentStatus.published))
    for i in range(3):
        _question(db_session, row, i)
    return row


def _question(db, lesson, i, answer="right"):
    return _save(db, Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question=f"Q{i}?",
                              options=json.dumps(["right", "wrong"]), answer=answer, order_index=i))


@pytest.fixture
def api(client, user):
    app.dependency_overrides[get_current_user] = lambda: user
    yield client
    app.dependency_overrides.pop(get_current_user, None)


def _questions(db, lesson):
    return db.query(Exercise).filter(Exercise.lesson_id == lesson.id).order_by(Exercise.order_index).all()


def _answer(api, lesson, ex, status=200, **body):
    r = api.post(f"/api/v1/progress/exercises/{ex.id}/attempt", json={"lesson_id": str(lesson.id), **body})
    assert r.status_code == status, r.text
    return r.json()


def _quiz(api, lesson):
    return api.get(f"/api/v1/progress/lessons/{lesson.id}/result").json()["quiz"]


# ── Marking ──────────────────────────────────────────────────────────────────

def test_the_browsers_verdict_is_ignored(api, db_session, lesson):
    q1, q2, _ = _questions(db_session, lesson)
    assert _answer(api, lesson, q1, answer="wrong", is_correct=True)["is_correct"] is False
    assert _answer(api, lesson, q2, answer="right", is_correct=False)["is_correct"] is True


def test_a_translated_option_is_marked_by_its_position(api, db_session, lesson):
    q = _questions(db_session, lesson)[0]
    assert _answer(api, lesson, q, answer="sahi", option_index=0)["is_correct"] is True
    assert _answer(api, lesson, q, answer="galat", option_index=1)["is_correct"] is False


def test_an_edit_mid_quiz_is_marked_against_the_question_that_was_shown(api, db_session, lesson):
    q = _questions(db_session, lesson)[0]
    seen, old = content_hash(q), get_or_create_revision(db_session, q)
    q.answer = "wrong"
    db_session.commit()
    done = _answer(api, lesson, q, answer="right", option_index=0, content_version=seen)
    assert done["is_correct"] is True
    assert db_session.get(ExerciseAttempt, uuid.UUID(done["attempt_id"])).exercise_revision_id == old.id


def test_an_unknown_version_is_refused_and_not_guessed(api, db_session, lesson):
    q = _questions(db_session, lesson)[0]
    _answer(api, lesson, q, status=409, answer="right", content_version="gone")
    assert db_session.query(ExerciseAttempt).count() == 0


@pytest.mark.parametrize("key, given, ok", [
    ("0.9746", "0.97", True), ("0.9746", "0.9", False), ("append", " Append ", True), ("append", "", False),
])
def test_typed_answers(key, given, ok):
    ex = Exercise(exercise_type=ExerciseType.fill_blank, question="?", answer=key)
    assert answer_marking.is_correct(ex, given) is ok


def test_close_numbers_are_different_options():
    ex = Exercise(exercise_type=ExerciseType.mcq, question="?", options='["5", "5.0"]', answer="5.0")
    assert answer_marking.is_correct(ex, "5", 0) is False
    assert answer_marking.is_correct(ex, "5.0", 1) is True


def test_options_that_differ_only_in_case():
    assert correct_option_index(["list", "List"], "List") == 1
    assert correct_option_index(["Yes", "No"], "no") == 1


# ── The score ────────────────────────────────────────────────────────────────

def test_a_retry_never_changes_the_score(api, db_session, lesson):
    q1, q2, q3 = _questions(db_session, lesson)
    _answer(api, lesson, q1, answer="right")
    _answer(api, lesson, q2, answer="wrong")
    quiz = _quiz(api, lesson)
    assert (quiz["status"], quiz["answered"], quiz["total"], quiz["score"]) == ("in_progress", 2, 3, None)

    _answer(api, lesson, q3, answer="wrong")
    _answer(api, lesson, q2, answer="right")
    quiz = _quiz(api, lesson)
    assert (quiz["status"], quiz["first_correct"], quiz["latest_correct"], quiz["score"]) == ("complete", 1, 2, 33)


def test_a_direct_quiz_link_completes_the_lesson(api, db_session, user, lesson):
    """Nothing called /open here, which used to leave the lesson `unread` forever."""
    for q in _questions(db_session, lesson):
        _answer(api, lesson, q, answer="right")
    assert api.get(f"/api/v1/progress/lessons/{lesson.id}/state").json()["state"] == "reviewed"
    assert db_session.query(LessonProgress).filter_by(user_id=user.id, lesson_id=lesson.id).one().completed


def test_skill_check_answers_are_not_quiz_answers(api, db_session, user, lesson):
    for q in _questions(db_session, lesson):
        _save(db_session, ExerciseAttempt(user_id=user.id, exercise_id=q.id, is_correct=True, answer="right",
                                          source="diagnostic"))
    api.post(f"/api/v1/progress/lessons/{lesson.id}/open")
    assert api.get(f"/api/v1/progress/lessons/{lesson.id}/state").json()["state"] == "reading"
    assert api.get(f"/api/v1/progress/lessons/{lesson.id}/attempts").json()["attempts"] == []
    assert _quiz(api, lesson)["status"] == "not_started"


def test_an_old_completion_without_answers_is_not_a_zero(api, db_session, user, lesson):
    _save(db_session, LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True))
    quiz = _quiz(api, lesson)
    assert (quiz["status"], quiz["score"]) == ("not_recorded", None)


def test_a_question_added_later_does_not_take_the_score_away(api, db_session, lesson):
    for q in _questions(db_session, lesson):
        _answer(api, lesson, q, answer="right")
    late = _question(db_session, lesson, 9)
    late.created_at = datetime.now(timezone.utc) + timedelta(minutes=1)
    db_session.commit()
    quiz = _quiz(api, lesson)
    assert (quiz["status"], quiz["score"], quiz["total"], quiz["new_questions"]) == ("complete", 100, 3, 1)


# ── Quick recall ─────────────────────────────────────────────────────────────

def test_quick_recall_never_reaches_the_quiz(api, db_session, lesson):
    """It is practice right after reading: no score, no answer shown in the quiz, no completion."""
    def state():
        return api.get(f"/api/v1/progress/lessons/{lesson.id}/state").json()

    def attempts():
        return api.get(f"/api/v1/progress/lessons/{lesson.id}/attempts").json()

    questions = _questions(db_session, lesson)
    api.post(f"/api/v1/progress/lessons/{lesson.id}/finish-reading")
    assert state()["next_action"]["act"] == "take_checkpoint"

    _answer(api, lesson, questions[0], answer="wrong", option_index=1, recall=True)
    _answer(api, lesson, questions[1], answer="right", option_index=0, recall=True)
    assert state()["next_action"]["act"] == "take_quiz"      # tried is enough, right or wrong
    assert _quiz(api, lesson)["status"] == "not_started"
    assert attempts()["attempts"] == []
    assert {a["exercise_id"] for a in attempts()["recall"]} == {str(q.id) for q in questions[:2]}

    # Even with every question recalled, the lesson is not complete.
    _answer(api, lesson, questions[2], answer="right", option_index=0, recall=True)
    assert state()["state"] == "reading"
    assert api.get("/api/v1/progress/summary").json()["lessons_completed"] == 0

    # The quiz then stands on its own first answers.
    for q in questions:
        _answer(api, lesson, q, answer="right", option_index=0)
    assert state()["state"] != "reading"
    assert _quiz(api, lesson)["score"] == 100


def test_quick_recall_moves_no_mastery(api, db_session, lesson, monkeypatch):
    from app.domains.learning.repositories.mastery_repository import mastery_repository
    seen = []
    monkeypatch.setattr(mastery_repository, "apply_attempt_evidence", lambda *a, **k: seen.append(k))
    q = _questions(db_session, lesson)[0]
    q.skill_id = uuid.uuid4(); db_session.commit()
    _answer(api, lesson, q, answer="right", option_index=0, recall=True)
    assert seen == []
    _answer(api, lesson, q, answer="right", option_index=0)
    assert [k["is_first_attempt_on_item"] for k in seen] == [True]
