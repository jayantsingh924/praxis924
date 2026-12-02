# Praxis924 — admin-active-learners-drilldown: batched active-learners list.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the "current lesson" shared signal and the batched list — both must never re-derive
"who is active" (reuses canonical-analytics-events' active_learner_ids) and must produce the
exact "explicit absence, not a guess" behavior the spec requires."""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.community.models.activity import LessonTimeSpent
from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.administration.services import analytics_metrics_service as metrics

NOW = datetime(2026, 8, 16, 12, 0, 0, tzinfo=timezone.utc)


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


def _lesson(db, tech_name=None):
    tech = Technology(name=tech_name or f"T-{_sfx()}", slug=f"t-{_sfx()}")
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
    return lesson, tech


# ── current_lesson_for_users ───────────────────────────────────────────────

def test_current_lesson_resolves_in_progress_time_tracked_lesson(db_session):
    learner = _learner(db_session)
    lesson, tech = _lesson(db_session, tech_name="Python")
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=False))
    db_session.add(LessonTimeSpent(
        user_id=learner.id, lesson_id=lesson.id, total_seconds=120, last_heartbeat_at=NOW,
    ))
    db_session.commit()

    result = metrics.current_lesson_for_users(db_session, [learner.id])
    assert learner.id in result
    assert result[learner.id]["title"] == lesson.title
    assert result[learner.id]["technology"] == "Python"
    # admin-learning-kpi-drilldowns: path (domain/framework) resolved by the
    # same query, no new join.
    assert result[learner.id]["domain"] == "Core"
    assert result[learner.id]["framework"] == "B"


def test_current_lesson_absent_when_only_completed_lessons(db_session):
    learner = _learner(db_session)
    lesson, _ = _lesson(db_session)
    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW,
    ))
    db_session.add(LessonTimeSpent(
        user_id=learner.id, lesson_id=lesson.id, total_seconds=300, last_heartbeat_at=NOW,
    ))
    db_session.commit()

    result = metrics.current_lesson_for_users(db_session, [learner.id])
    assert learner.id not in result


def test_current_lesson_picks_most_recently_time_tracked_of_several_in_progress(db_session):
    learner = _learner(db_session)
    old_lesson, _ = _lesson(db_session, tech_name="Old")
    new_lesson, _ = _lesson(db_session, tech_name="New")
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=old_lesson.id, completed=False))
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=new_lesson.id, completed=False))
    db_session.add(LessonTimeSpent(
        user_id=learner.id, lesson_id=old_lesson.id, total_seconds=60,
        last_heartbeat_at=NOW - timedelta(days=5),
    ))
    db_session.add(LessonTimeSpent(
        user_id=learner.id, lesson_id=new_lesson.id, total_seconds=60, last_heartbeat_at=NOW,
    ))
    db_session.commit()

    result = metrics.current_lesson_for_users(db_session, [learner.id])
    assert result[learner.id]["title"] == new_lesson.title


def test_current_lesson_empty_input_returns_empty_dict(db_session):
    assert metrics.current_lesson_for_users(db_session, []) == {}


# ── active_learners_list ─────────────────────────────────────────────────────

def test_active_learners_list_excludes_logins_only_learner(db_session):
    """The canonical definition, reused (not re-derived) — a login-only learner
    must not appear here either."""
    login_only = _learner(db_session)
    result = metrics.active_learners_list(db_session, since=NOW - timedelta(days=7))
    ids = {row["user_id"] for row in result["items"]}
    assert login_only.id not in ids


def test_active_learners_list_includes_completions_only_learner_with_no_current_lesson(db_session):
    learner = _learner(db_session)
    lesson, _ = _lesson(db_session)
    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lesson.id, completed=True, completed_at=NOW,
    ))
    db_session.commit()

    result = metrics.active_learners_list(db_session, since=NOW - timedelta(days=7))
    row = next(r for r in result["items"] if r["user_id"] == learner.id)
    assert row["current_lesson"] is None  # explicit absence, not a guess
    assert row["last_learning_activity"] is not None


def test_active_learners_list_reports_current_lesson_accuracy_and_completion(db_session):
    learner = _learner(db_session)
    lesson1, tech = _lesson(db_session, tech_name="Python")
    lesson2, _ = _lesson(db_session)
    ex = Exercise(lesson_id=lesson1.id, exercise_type=ExerciseType.mcq, question="Q?", answer="a", order_index=0)
    db_session.add(ex)
    db_session.commit()
    db_session.refresh(ex)

    # Completed one lesson, in-progress on another (tracked), 2/3 exercises correct.
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson2.id, completed=True, completed_at=NOW))
    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson1.id, completed=False))
    db_session.add(LessonTimeSpent(user_id=learner.id, lesson_id=lesson1.id, total_seconds=60, last_heartbeat_at=NOW))
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson1.id, is_correct=True, answer="a", created_at=NOW))
    db_session.add(ExerciseAttempt(user_id=learner.id, exercise_id=ex.id, lesson_id=lesson1.id, is_correct=False, answer="b", created_at=NOW))
    db_session.commit()

    result = metrics.active_learners_list(db_session, since=NOW - timedelta(days=7))
    row = next(r for r in result["items"] if r["user_id"] == learner.id)
    assert row["current_lesson"]["technology"] == "Python"
    assert row["accuracy_pct"] == 50
    assert row["completion_pct"] > 0


def test_active_learners_list_pagination(db_session):
    lessons = []
    for i in range(3):
        learner = _learner(db_session)
        lesson, _ = _lesson(db_session)
        db_session.add(LessonProgress(
            user_id=learner.id, lesson_id=lesson.id, completed=True,
            completed_at=NOW - timedelta(minutes=i),
        ))
        lessons.append(lesson)
    db_session.commit()

    page1 = metrics.active_learners_list(db_session, since=NOW - timedelta(days=7), limit=2, offset=0)
    page2 = metrics.active_learners_list(db_session, since=NOW - timedelta(days=7), limit=2, offset=2)

    assert len(page1["items"]) == 2
    assert page1["total"] >= 3
    assert len(page2["items"]) >= 1
    # No overlap between pages.
    assert {r["user_id"] for r in page1["items"]}.isdisjoint({r["user_id"] for r in page2["items"]})


def test_active_learners_list_empty_when_nobody_active(db_session):
    result = metrics.active_learners_list(db_session, since=NOW)
    assert result == {"items": [], "total": 0}
