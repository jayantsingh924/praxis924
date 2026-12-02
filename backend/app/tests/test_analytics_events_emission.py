# Praxis924 — analytics event emission at the five canonical write points.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""canonical-analytics-events: proves each of the five emission points (login, session end,
lesson completion, exercise attempt, challenge submission) records exactly one analytics_events
row of the right type, AND that the underlying action still succeeds even if emission fails."""
import uuid
from datetime import datetime, timezone

from app.core.security import get_password_hash
from app.domains.administration.models.analytics_event import AnalyticsEvent
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.challenge import LessonChallenge
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.repositories.challenge_repository import challenge_repository
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.administration.services import analytics_events_service as ae


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _make_user(db) -> User:
    u = User(
        email=f"u-{_sfx()}@domain.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner", experience_level=ExperienceLevel.fresher,
        target_role="Developer", role=UserRole.user, is_active=True,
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


def _events(db, user_id, event_type):
    return db.query(AnalyticsEvent).filter(
        AnalyticsEvent.user_id == user_id, AnalyticsEvent.event_type == event_type,
    ).all()


# ── 1. Login → session_started ─────────────────────────────────────────────

def test_login_emits_session_started(db_session, client):
    email = f"login-{_sfx()}@domain.com"
    client.post("/api/v1/auth/register", json={
        "email": email, "password": "strongPassword123!", "full_name": "Login Test",
        "experience_level": "fresher", "target_role": "Dev",
    })
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    assert resp.status_code == 200, resp.text

    from app.domains.identity.models.user import User as UserModel
    user = db_session.query(UserModel).filter(UserModel.email == email).first()
    events = _events(db_session, user.id, ae.SESSION_STARTED)
    assert len(events) == 1


# ── 2. Session end → session_ended ─────────────────────────────────────────

def test_session_end_emits_session_ended(db_session, client):
    email = f"logout-{_sfx()}@domain.com"
    client.post("/api/v1/auth/register", json={
        "email": email, "password": "strongPassword123!", "full_name": "Logout Test",
        "experience_level": "fresher", "target_role": "Dev",
    })
    login = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    body = login.json()
    headers = {"Authorization": f"Bearer {body['access_token']}"}

    resp = client.post("/api/v1/activity/session/end", json={"session_id": body["session_id"]}, headers=headers)
    assert resp.status_code == 200, resp.text

    from app.domains.identity.models.user import User as UserModel
    user = db_session.query(UserModel).filter(UserModel.email == email).first()
    events = _events(db_session, user.id, ae.SESSION_ENDED)
    assert len(events) == 1


# ── 3. Lesson completion → lesson_completed ────────────────────────────────

def test_lesson_completion_emits_lesson_completed(db_session):
    user = _make_user(db_session)
    lesson = _lesson(db_session)

    progress_repository.set_lesson_complete(db_session, user.id, lesson.id, True)

    events = _events(db_session, user.id, ae.LESSON_COMPLETED)
    assert len(events) == 1
    assert events[0].lesson_id == lesson.id


# ── 4. Exercise attempt → exercise_attempted ───────────────────────────────

def test_exercise_attempt_emits_exercise_attempted(db_session):
    user = _make_user(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)

    progress_repository.record_attempt(
        db_session, user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
        is_correct=True, answer="a",
    )

    events = _events(db_session, user.id, ae.EXERCISE_ATTEMPTED)
    assert len(events) == 1
    assert events[0].exercise_id == ex.id
    assert events[0].payload == {"is_correct": True}


# ── 5. Challenge submission → challenge_submitted (Submit only, not Run) ──

def test_challenge_submit_emits_challenge_submitted(db_session):
    user = _make_user(db_session)
    lesson = _lesson(db_session)
    challenge = LessonChallenge(lesson_id=lesson.id, title="Two Sum")
    db_session.add(challenge)
    db_session.commit()
    db_session.refresh(challenge)

    # A Run must NOT emit — it's a dry-run, not a submission.
    challenge_repository.record_attempt(
        db_session, user_id=user.id, challenge_id=challenge.id, lesson_id=lesson.id,
        code="print(1)", is_submit=False, passed=False, feedback="", scores=None,
    )
    assert _events(db_session, user.id, ae.CHALLENGE_SUBMITTED) == []

    # A real Submit must emit exactly one event.
    challenge_repository.record_attempt(
        db_session, user_id=user.id, challenge_id=challenge.id, lesson_id=lesson.id,
        code="print(1)", is_submit=True, passed=True, feedback="", scores={"correctness": 100},
    )
    events = _events(db_session, user.id, ae.CHALLENGE_SUBMITTED)
    assert len(events) == 1
    assert events[0].payload == {"passed": True}


# ── Emission failure must never break the underlying action ────────────────

def test_emission_failure_does_not_break_lesson_completion(db_session, monkeypatch):
    user = _make_user(db_session)
    lesson = _lesson(db_session)

    def _boom(*a, **k):
        raise RuntimeError("simulated analytics outage")

    monkeypatch.setattr(ae.analytics_events, "emit", _boom)

    # Must not raise, and the completion itself must still be recorded.
    row = progress_repository.set_lesson_complete(db_session, user.id, lesson.id, True)
    assert row.completed is True
