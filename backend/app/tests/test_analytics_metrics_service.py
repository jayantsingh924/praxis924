# Praxis924 — canonical analytics metrics tests (canonical-analytics-events).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the exact defect this proposal fixes: a logins-only learner must NOT count as
"active", while a completions-only or challenge-only learner MUST — the prior
admin_analytics.py definition (exercise attempts only) got both of these wrong."""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.community.models.activity import UserSession
from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.administration.services import analytics_metrics_service as metrics

NOW = datetime(2026, 8, 15, 12, 0, 0, tzinfo=timezone.utc)


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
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


def test_active_learner_ids_excludes_logins_only(db_session):
    """The exact defect this proposal fixes — a login must not make a learner 'active'."""
    login_only = _learner(db_session)
    db_session.add(UserSession(user_id=login_only.id, login_at=NOW, last_seen_at=NOW))
    db_session.commit()

    ids = metrics.active_learner_ids(db_session, since=NOW - timedelta(days=7))
    assert login_only.id not in ids


def test_active_learner_ids_includes_completions_only(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW,
    ))
    db_session.commit()

    ids = metrics.active_learner_ids(db_session, since=NOW - timedelta(days=7))
    assert learner.id in ids


def test_active_learner_ids_includes_exercise_attempts(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    db_session.add(ExerciseAttempt(
        user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a",
        created_at=NOW,
    ))
    db_session.commit()

    ids = metrics.active_learner_ids(db_session, since=NOW - timedelta(days=7))
    assert learner.id in ids


def test_active_learner_ids_includes_challenge_submissions_only(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    challenge = LessonChallenge(lesson_id=lesson.id, title="Two Sum")
    db_session.add(challenge)
    db_session.commit()
    db_session.refresh(challenge)
    db_session.add(ChallengeAttempt(
        user_id=learner.id, challenge_id=challenge.id, lesson_id=lesson.id,
        code="x", is_submit=True, passed=True, feedback="", created_at=NOW,
    ))
    db_session.commit()

    ids = metrics.active_learner_ids(db_session, since=NOW - timedelta(days=7))
    assert learner.id in ids


def test_active_learner_ids_excludes_challenge_runs_not_submits(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    challenge = LessonChallenge(lesson_id=lesson.id, title="Two Sum")
    db_session.add(challenge)
    db_session.commit()
    db_session.refresh(challenge)
    db_session.add(ChallengeAttempt(
        user_id=learner.id, challenge_id=challenge.id, lesson_id=lesson.id,
        code="x", is_submit=False, passed=False, feedback="", created_at=NOW,
    ))
    db_session.commit()

    ids = metrics.active_learner_ids(db_session, since=NOW - timedelta(days=7))
    assert learner.id not in ids


def test_active_learner_ids_excludes_activity_outside_the_window(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lesson.id, completed=True,
        completed_at=NOW - timedelta(days=30),
    ))
    db_session.commit()

    ids = metrics.active_learner_ids(db_session, since=NOW - timedelta(days=7))
    assert learner.id not in ids


def test_active_learners_count_dedupes_across_activity_types(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    # Same learner completes a lesson AND attempts an exercise — must count once, not twice.
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a", created_at=NOW))
    db_session.commit()

    assert metrics.active_learners_count(db_session, since=NOW - timedelta(days=7)) == 1


def test_completions_and_total_completions(db_session):
    learner = _learner(db_session)
    lesson1 = _lesson(db_session)
    lesson2 = _lesson(db_session)
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson1.id, completed=True, completed_at=NOW))
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson2.id, completed=True, completed_at=NOW - timedelta(days=30)))
    db_session.commit()

    assert metrics.completions(db_session, since=NOW - timedelta(days=7)) == 1
    assert metrics.total_completions(db_session) == 2


def test_accuracy(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=True, answer="a", created_at=NOW))
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson.id, is_correct=False, answer="b", created_at=NOW))
    db_session.commit()

    result = metrics.accuracy(db_session, since=NOW - timedelta(days=7))
    assert result == {"attempts": 2, "correct": 1, "accuracy_pct": 50}


def test_accuracy_with_zero_attempts_does_not_divide_by_zero(db_session):
    result = metrics.accuracy(db_session, since=NOW)
    assert result == {"attempts": 0, "correct": 0, "accuracy_pct": 0}


def test_daily_active_learners(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    today = NOW.date()
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db_session.commit()

    assert metrics.daily_active_learners(db_session, today) == 1
    assert metrics.daily_active_learners(db_session, today - timedelta(days=1)) == 0


def test_weekly_active_learners(db_session):
    learner = _learner(db_session)
    lesson = _lesson(db_session)
    week_start = (NOW - timedelta(days=3)).date()
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db_session.commit()

    assert metrics.weekly_active_learners(db_session, week_start) == 1
    assert metrics.weekly_active_learners(db_session, week_start - timedelta(days=14)) == 0
