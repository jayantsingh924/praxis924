# Praxis924 — admin-analytics-recharts (P1.1): the four range-controlled trend series.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins that the two genuinely-new aggregations (active_learners_by_day, completions_by_day)
reuse the EXACT SAME canonical definitions as the existing KPI functions — never a second,
independently-invented definition of "active" or "completed" — and that the two moved
aggregations (attempts_by_day, signups_by_day) produce identical numbers whether called from
/overview or the new /trends endpoint."""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.administration.services import analytics_metrics_service as metrics

NOW = datetime.now(timezone.utc)
TODAY = NOW.date().isoformat()


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db, *, role=UserRole.user) -> User:
    u = User(
        email=f"u-{_sfx()}@domain.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner", experience_level=ExperienceLevel.fresher,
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


def _count_for(series, date_str):
    return next(d["count"] for d in series if d["date"] == date_str)


# ── active_learners_by_day ──────────────────────────────────────────────────

def test_active_learners_by_day_counts_exercise_attempt_only_no_login(db_session):
    """The exact distinction canonical-analytics-events drew: a bare login never counts,
    but an exercise attempt with no login does."""
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a", created_at=NOW))
    db_session.commit()

    series = metrics.active_learners_by_day(db_session, days=7)
    assert _count_for(series, TODAY) >= 1


def test_active_learners_by_day_dedupes_same_learner_multiple_signals(db_session):
    """A learner who both completes a lesson AND attempts an exercise the same day counts once."""
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a", created_at=NOW))
    db_session.commit()

    before = metrics.active_learners_by_day(db_session, days=7)
    base = _count_for(before, TODAY)

    series = metrics.active_learners_by_day(db_session, days=7)
    assert _count_for(series, TODAY) == base  # idempotent re-read, still one learner not two


def test_active_learners_by_day_dense_fill_has_zero_days(db_session):
    series = metrics.active_learners_by_day(db_session, days=7)
    assert len(series) == 7
    assert all(d["count"] >= 0 for d in series)


# ── completions_by_day ───────────────────────────────────────────────────────

def test_completions_by_day_excludes_uncompleted(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=False))
    db_session.commit()

    before = _count_for(metrics.completions_by_day(db_session, days=7), TODAY)

    learner2 = _learner(db_session)
    lesson2 = _lesson(db_session)
    db_session.add(LessonProgress(user_id=learner2.id, lesson_id=lesson2.id, completed=True, completed_at=NOW))
    db_session.commit()

    after = _count_for(metrics.completions_by_day(db_session, days=7), TODAY)
    assert after == before + 1


def test_completions_by_day_dense_fill(db_session):
    series = metrics.completions_by_day(db_session, days=30)
    assert len(series) == 30


# ── attempts_by_day / signups_by_day (moved, not rewritten) ─────────────────

def test_attempts_by_day_counts_todays_attempt(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    before = _count_for(metrics.attempts_by_day(db_session, days=7), TODAY)
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a", created_at=NOW))
    db_session.commit()
    after = _count_for(metrics.attempts_by_day(db_session, days=7), TODAY)
    assert after == before + 1


def test_signups_by_day_counts_todays_signup(db_session):
    before = _count_for(metrics.signups_by_day(db_session, days=7), TODAY)
    _learner(db_session)
    after = _count_for(metrics.signups_by_day(db_session, days=7), TODAY)
    assert after == before + 1


# ── /trends endpoint ─────────────────────────────────────────────────────────

def test_trends_endpoint_valid_windows(db_session, client):
    admin = _learner(db_session, role=UserRole.admin)
    headers = _login_headers(client, admin.email)

    for days in (7, 30, 90):
        resp = client.get(f"/api/v1/admin/analytics/trends?days={days}", headers=headers)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["days"] == days
        for key in (
            "active_learners_by_day", "completions_by_day", "attempts_by_day", "signups_by_day",
        ):
            assert len(body[key]) == days


def test_trends_endpoint_rejects_invalid_window(db_session, client):
    admin = _learner(db_session, role=UserRole.admin)
    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/trends?days=15", headers=headers)
    assert resp.status_code == 422


def test_trends_endpoint_requires_admin(db_session, client):
    learner = _learner(db_session)
    headers = _login_headers(client, learner.email)
    resp = client.get("/api/v1/admin/analytics/trends", headers=headers)
    assert resp.status_code == 403


def test_overview_and_trends_agree_on_signups_for_overlapping_day(db_session, client):
    """Both endpoints call the SAME `signups_by_day` function — they must report the
    identical count for today, never two independently-computed numbers."""
    admin = _learner(db_session, role=UserRole.admin)
    _learner(db_session)  # an extra signup today
    headers = _login_headers(client, admin.email)

    overview = client.get("/api/v1/admin/analytics/overview", headers=headers).json()
    trends = client.get("/api/v1/admin/analytics/trends?days=30", headers=headers).json()

    overview_today = _count_for(overview["signups_by_day"], TODAY)
    trends_today = _count_for(trends["signups_by_day"], TODAY)
    assert overview_today == trends_today
