# Praxis924 — admin learner drill-down: GET /admin/users/{id}/attempts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the two rules that make this endpoint safe to show an admin.

The activity timeline could only say "Answered an exercise correctly", so there was
no way to see WHAT a learner got wrong. This endpoint adds that — and in doing so
inherits the two traps the attempts model exists to avoid:

* an orphaned attempt (`exercise_id IS NULL`, ADR 0010) must still be returned; an
  inner join would drop it and under-report the learner's history;
* the question must come from the attempt's immutable revision snapshot, never from
  the exercise's current content — a regenerated slot is a DIFFERENT question, and
  showing it would tell an admin "here is what they got wrong" about something the
  learner never saw.

Mirrors the case list already proven for the learner-facing read path in
test_lesson_attempts_read_path.py.
"""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.services.exercise_revisions import UNAVAILABLE_QUESTION, get_or_create_revision


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _make_user(db, *, role=UserRole.user) -> User:
    u = User(
        email=f"u-{_sfx()}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner",
        experience_level=ExperienceLevel.fresher,
        target_role="Python Developer",
        role=role,
        is_active=True,
    )
    db.add(u); db.commit(); db.refresh(u)
    return u


def _headers(client, user) -> dict:
    """Real token, so `require_admin` is genuinely exercised rather than stubbed."""
    r = client.post("/api/v1/auth/token", json={"email": user.email, "password": "strongPassword123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _lesson(db, n=2):
    tech = Technology(name=f"T-{_sfx()}", slug=f"t-{_sfx()}")
    db.add(tech); db.commit()
    d = Domain(technology_id=tech.id, name="Core", slug=f"core-{_sfx()}", kind="core")
    db.add(d); db.commit()
    fw = Framework(domain_id=d.id, name="B", slug=f"b-{_sfx()}")
    db.add(fw); db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title=f"Lesson-{_sfx()}", slug=f"l-{_sfx()}",
        status=ContentStatus.published,
    )
    db.add(lesson); db.commit(); db.refresh(lesson)
    exs = []
    for i in range(n):
        # No `options`: it is JSONB on Exercise and the SQLite test engine cannot
        # bind a list to it (same note as the learner-side read-path test).
        ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
                      question=f"Q{i}?", answer="a", order_index=i)
        db.add(ex); exs.append(ex)
    db.commit()
    for e in exs:
        db.refresh(e)
    return lesson, exs


def _attempt(db, user, lesson, ex, *, correct=True, answer="a", revision_id=None, at=None):
    a = ExerciseAttempt(
        user_id=user.id,
        exercise_id=ex.id if ex is not None else None,
        lesson_id=lesson.id if lesson is not None else None,
        is_correct=correct, answer=answer, exercise_revision_id=revision_id,
    )
    if at is not None:
        a.created_at = at
    db.add(a); db.commit(); db.refresh(a)
    return a


def _get(client, headers, user_id, **params):
    r = client.get(f"/api/v1/admin/users/{user_id}/attempts", headers=headers, params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_attempts_are_newest_first_with_the_snapshot_question(client, db_session):
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session)
    lesson, exs = _lesson(db_session)
    rev0 = get_or_create_revision(db_session, exs[0])
    rev1 = get_or_create_revision(db_session, exs[1])
    db_session.commit()

    now = datetime.now(timezone.utc)
    _attempt(db_session, learner, lesson, exs[0], answer="a", revision_id=rev0.id,
             at=now - timedelta(minutes=10))
    _attempt(db_session, learner, lesson, exs[1], correct=False, answer="b",
             revision_id=rev1.id, at=now - timedelta(minutes=1))

    body = _get(client, _headers(client, admin), learner.id)
    assert body["total"] == 2
    out = body["attempts"]
    # Newest first.
    assert out[0]["question"] == "Q1?"
    assert out[0]["is_correct"] is False
    assert out[0]["answer"] == "b"
    assert out[0]["snapshot_available"] is True
    assert out[0]["lesson_title"] == lesson.title
    assert out[1]["question"] == "Q0?"


def test_attempt_against_a_regenerated_question_shows_the_snapshot_not_live_content(client, db_session):
    """The whole point of the revision table: history must not be rewritten."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session)
    lesson, exs = _lesson(db_session, n=1)
    rev = get_or_create_revision(db_session, exs[0])
    db_session.commit()
    _attempt(db_session, learner, lesson, exs[0], answer="a", revision_id=rev.id)

    # Regenerate the slot: same exercise row, different content.
    exs[0].question = "COMPLETELY DIFFERENT QUESTION?"
    db_session.commit()

    out = _get(client, _headers(client, admin), learner.id)["attempts"]
    assert out[0]["question"] == "Q0?"
    assert "DIFFERENT" not in out[0]["question"]


def test_pre_snapshot_attempt_is_flagged_not_an_error(client, db_session):
    """`exercise_revision_id IS NULL` is permanent for pre-Stage-3 attempts."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session)
    lesson, exs = _lesson(db_session, n=1)
    _attempt(db_session, learner, lesson, exs[0], answer="a", revision_id=None)

    out = _get(client, _headers(client, admin), learner.id)["attempts"]
    assert out[0]["snapshot_available"] is False
    assert out[0]["question"] == UNAVAILABLE_QUESTION
    assert out[0]["correct_answer"] is None
    # The attempt itself is still real history and must be reported.
    assert out[0]["answer"] == "a"


def test_orphaned_attempt_still_appears(client, db_session):
    """Regression guard for the LEFT OUTER JOIN.

    An attempt whose exercise AND lesson are gone must still be listed. With an
    inner join it silently vanishes, which understates what the learner did.
    """
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session)
    lesson, exs = _lesson(db_session, n=1)
    _attempt(db_session, learner, lesson, exs[0], revision_id=None)
    # Fully orphaned: no exercise, no lesson.
    _attempt(db_session, learner, None, None, correct=False, answer="stale", revision_id=None)

    body = _get(client, _headers(client, admin), learner.id)
    assert body["total"] == 2
    orphans = [a for a in body["attempts"] if a["exercise_id"] is None]
    assert len(orphans) == 1
    assert orphans[0]["lesson_id"] is None
    assert orphans[0]["lesson_title"] is None
    assert orphans[0]["answer"] == "stale"


def test_lesson_id_filter_scopes_to_one_lesson(client, db_session):
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session)
    lesson_a, exs_a = _lesson(db_session, n=1)
    lesson_b, exs_b = _lesson(db_session, n=1)
    _attempt(db_session, learner, lesson_a, exs_a[0])
    _attempt(db_session, learner, lesson_b, exs_b[0])

    body = _get(client, _headers(client, admin), learner.id, lesson_id=str(lesson_a.id))
    assert body["total"] == 1
    assert body["attempts"][0]["lesson_id"] == str(lesson_a.id)


def test_a_non_admin_cannot_read_attempts(client, db_session):
    learner = _make_user(db_session)
    other = _make_user(db_session)
    r = client.get(
        f"/api/v1/admin/users/{learner.id}/attempts",
        headers=_headers(client, other),
    )
    assert r.status_code == 403, r.text
