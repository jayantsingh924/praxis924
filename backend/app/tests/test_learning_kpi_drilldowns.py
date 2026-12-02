# Praxis924 — admin-learning-kpi-drilldowns: platform-wide recent completions/attempts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the two genuinely-missing gaps this change closes: individual completion/attempt EVENTS
across ALL learners (not grouped by lesson, not scoped to one learner)."""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.administration.services import analytics_metrics_service as metrics

NOW = datetime(2026, 8, 16, 12, 0, 0, tzinfo=timezone.utc)


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db, name="Learner", *, role=UserRole.user) -> User:
    u = User(
        email=f"u-{_sfx()}@domain.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name=name, experience_level=ExperienceLevel.fresher,
        target_role="Developer", role=role, is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _lesson(db):
    tech = Technology(name=f"T-{_sfx()}", slug=f"t-{_sfx()}")
    db.add(tech)
    db.commit()
    domain = Domain(technology_id=tech.id, name="Core", slug=f"core-{_sfx()}", kind="core")
    db.add(domain)
    db.commit()
    fw = Framework(domain_id=domain.id, name="B", slug=f"b-{_sfx()}")
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title=f"Lesson-{_sfx()}", slug=f"l-{_sfx()}",
        status=ContentStatus.published,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


# ── recent_completions ───────────────────────────────────────────────────────

def test_recent_completions_lists_individual_events_across_learners(db_session):
    a = _learner(db_session, "Alice")
    b = _learner(db_session, "Bob")
    lesson1 = _lesson(db_session)
    lesson2 = _lesson(db_session)
    db_session.add(LessonProgress(user_id=a.id, lesson_id=lesson1.id, completed=True, completed_at=NOW))
    db_session.add(LessonProgress(user_id=b.id, lesson_id=lesson2.id, completed=True, completed_at=NOW - timedelta(minutes=5)))
    db_session.commit()

    result = metrics.recent_completions(db_session)
    names = [r["full_name"] for r in result["items"]]
    assert "Alice" in names and "Bob" in names
    assert result["total"] >= 2
    # Newest first.
    assert result["items"][0]["full_name"] == "Alice"


def test_recent_completions_excludes_uncompleted(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=False))
    db_session.commit()

    result = metrics.recent_completions(db_session)
    assert all(r["user_id"] != learner.id for r in result["items"])


def test_recent_completions_pagination(db_session):
    lesson = _lesson(db_session)
    for i in range(3):
        learner = _learner(db_session, f"L{i}")
        db_session.add(LessonProgress(
            user_id=learner.id, lesson_id=lesson.id, completed=True,
            completed_at=NOW - timedelta(minutes=i),
        ))
    db_session.commit()

    page = metrics.recent_completions(db_session, limit=2, offset=0)
    assert len(page["items"]) == 2
    assert page["total"] >= 3


def test_recent_completions_empty_state(db_session):
    result = metrics.recent_completions(db_session)
    assert result == {"items": [], "total": 0}


# ── recent_attempts ──────────────────────────────────────────────────────────

def test_recent_attempts_lists_individual_events_with_learner_attribution(db_session):
    a = _learner(db_session, "Alice")
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    db_session.add(ExerciseAttempt(
        user_id=a.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a", created_at=NOW,
    ))
    db_session.commit()

    result = metrics.recent_attempts(db_session)
    row = next(r for r in result["items"] if r["learner_id"] == a.id)
    assert row["learner_name"] == "Alice"
    assert row["is_correct"] is True


def test_recent_attempts_includes_orphaned_lesson_attempts(db_session):
    """ExerciseAttempt.lesson_id/exercise_id are nullable by design (ADR 0010) —
    an outer join must not drop these rows."""
    learner = _learner(db_session)
    db_session.add(ExerciseAttempt(
        user_id=learner.id, exercise_id=None, lesson_id=None, is_correct=False, answer="x", created_at=NOW,
    ))
    db_session.commit()

    result = metrics.recent_attempts(db_session)
    row = next(r for r in result["items"] if r["learner_id"] == learner.id)
    assert row["lesson_title"] is None
    assert row["snapshot_available"] is False


def test_recent_attempts_pagination(db_session):
    learner = _learner(db_session)
    for i in range(3):
        db_session.add(ExerciseAttempt(
            user_id=learner.id, exercise_id=None, lesson_id=None, is_correct=True, answer="a",
            created_at=NOW - timedelta(minutes=i),
        ))
    db_session.commit()

    page = metrics.recent_attempts(db_session, limit=2, offset=0)
    assert len(page["items"]) == 2
    assert page["total"] >= 3


# ── endpoints ────────────────────────────────────────────────────────────────

def test_recent_completions_endpoint(db_session, client):
    admin = _learner(db_session, "Admin", role=UserRole.admin)
    headers = _login_headers(client, admin.email)

    resp = client.get("/api/v1/admin/analytics/recent-completions", headers=headers)
    assert resp.status_code == 200, resp.text
    assert "items" in resp.json() and "total" in resp.json()


def test_recent_completions_endpoint_requires_admin(db_session, client):
    learner = _learner(db_session)
    headers = _login_headers(client, learner.email)
    resp = client.get("/api/v1/admin/analytics/recent-completions", headers=headers)
    assert resp.status_code == 403


def test_recent_attempts_endpoint(db_session, client):
    admin = _learner(db_session, "Admin", role=UserRole.admin)
    headers = _login_headers(client, admin.email)

    resp = client.get("/api/v1/admin/analytics/recent-attempts", headers=headers)
    assert resp.status_code == 200, resp.text
    assert "items" in resp.json() and "total" in resp.json()


def test_recent_attempts_endpoint_requires_admin(db_session, client):
    learner = _learner(db_session)
    headers = _login_headers(client, learner.email)
    resp = client.get("/api/v1/admin/analytics/recent-attempts", headers=headers)
    assert resp.status_code == 403
