# Praxis924 — GET /admin/users/{user_id}/report (learner-report-card-v2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Integration coverage for the canonical learner report endpoint. The specific
scenario in `test_report_login_only_learner_matches_reported_bug` is the exact
repro from the bug report this change exists to fix: a learner with one login
and zero lesson/exercise history whose admin PDF used to read
'Last active: never' on the dashboard but 'No activity in 20 days' next to
'Logged in 7/25/2026' in the SAME downloaded PDF."""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.community.models.activity import UserSession
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole

NOW = datetime.now(timezone.utc)


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _make_user(db, *, role=UserRole.user, created_at=None) -> User:
    u = User(
        email=f"u-{_sfx()}@praxis-dev.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner Report Test",
        experience_level=ExperienceLevel.fresher,
        target_role="Python Developer",
        role=role,
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    if created_at is not None:
        u.created_at = created_at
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


def test_report_login_only_learner_matches_reported_bug(db_session, client):
    """One login 20 days ago, zero lesson/exercise history, joined 60 days ago.
    Must NOT read 'Last active: never' anywhere while ALSO showing a login —
    engagement.verdict must be learning-specific, sessions must reflect the one
    real login, and recent_activity.learning must be an explicit empty list."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session, created_at=NOW - timedelta(days=60))

    # No ended_at: an old, unended session still correctly reads as offline
    # (last_seen_at is far outside ONLINE_WINDOW_SECONDS) and keeps the account
    # event count at exactly one login, no separate logout event.
    login_at = NOW - timedelta(days=20)
    db_session.add(UserSession(
        user_id=learner.id, login_at=login_at, last_seen_at=login_at, active_seconds=300,
    ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["account"]["status"] == "active"
    assert body["presence"]["is_online"] is False

    # The bug: dashboard said "never", PDF said "20 days" + showed a login.
    # The canonical report must be internally consistent about which kind of
    # activity is absent.
    assert body["engagement"]["grade"] == "D"
    assert body["engagement"]["score"] == 25
    assert "learning activity" in body["engagement"]["verdict"]
    assert not body["engagement"]["verdict"].lower().startswith("no activity")

    assert body["learning_progress"]["completion_pct"] == 0
    assert body["learning_progress"]["lessons_remaining"] == body["learning_progress"]["lessons_total"]

    assert body["sessions"]["login_count"] == 1
    assert body["sessions"]["total_time_seconds"] is not None  # a real login happened — never null
    assert body["sessions"]["last_login_at"] is not None

    assert body["recent_activity"]["learning"] == []
    assert len(body["recent_activity"]["account"]) == 1
    assert body["recent_activity"]["account"][0]["type"] == "login"

    assert body["learning_progress"]["status"] == "not_started"
    # This learner never started any lesson/exercise — "not_started" takes
    # priority over the engagement grade, so the recommendation is factual
    # ("hasn't started") rather than implying they engaged and then dropped
    # off (which "re_engage" would).
    assert body["recommendation"]["action"] == "encourage_start"


def test_report_splits_recent_activity_into_learning_and_account(db_session, client):
    """A learner with one login AND one completed lesson AND one exercise
    attempt must show all three events, correctly bucketed — never merged into
    one undifferentiated feed."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session, created_at=NOW - timedelta(days=30))
    lesson = _lesson(db_session)

    login_at = NOW - timedelta(days=1)
    db_session.add(UserSession(
        user_id=learner.id, login_at=login_at, last_seen_at=login_at, active_seconds=600,
    ))
    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lesson.id, completed=True,
        completed_at=NOW - timedelta(hours=2),
    ))
    db_session.add(ExerciseAttempt(
        user_id=learner.id, lesson_id=lesson.id, exercise_id=None,
        is_correct=True, answer="a",
    ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    learning_types = {e["type"] for e in body["recent_activity"]["learning"]}
    account_types = {e["type"] for e in body["recent_activity"]["account"]}
    assert learning_types == {"lesson_completed", "exercise_attempt"}
    assert account_types == {"login"}
    # No cross-contamination — a login never appears in the learning bucket.
    assert "login" not in learning_types
    assert "lesson_completed" not in account_types


def test_report_never_logged_in_learner_has_null_session_times(db_session, client):
    """login_count == 0 must produce null time fields, not 0 — the schema
    distinguishes 'not tracked' from a real measured zero."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session, created_at=NOW - timedelta(days=10))

    headers = _login_headers(client, admin.email)
    resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["sessions"]["login_count"] == 0
    assert body["sessions"]["total_time_seconds"] is None
    assert body["sessions"]["avg_session_seconds"] is None
    assert body["sessions"]["last_login_at"] is None
    assert body["presence"]["is_online"] is False


def test_report_lapsed_learner_gets_re_engage_not_encourage_start(db_session, client):
    """A learner who DID make real progress once (completed a lesson) and has
    since gone quiet for 40 days is a different case from never-started — the
    recommendation must say 're_engage', not 'encourage_start'."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session, created_at=NOW - timedelta(days=90))
    lesson1 = _lesson(db_session)
    _lesson(db_session)  # a second published lesson, left incomplete, so completion < 100%

    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lesson1.id, completed=True,
        completed_at=NOW - timedelta(days=40),
    ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["learning_progress"]["status"] == "in_progress"
    assert body["engagement"]["grade"] == "D"
    assert body["recommendation"]["action"] == "re_engage"


def test_report_early_learner_who_studied_yesterday_gets_no_re_engage(db_session, client):
    """The prod repro (2026-08-28): an ACTIVE learner reading as "send a
    come-back email".

    Completion carries 40% of the engagement score against the whole published
    curriculum, so an early learner is dominated by that one term: the real
    account had 9/152 lessons = 6% completion contributing 2.4 of 40 points,
    which pinned the score at 44 = grade "D" — even though the recency term
    scored a full 20/20 because they had studied the night before. Grade "D" is
    therefore NOT evidence of going quiet here, and recent learning must veto
    the `re_engage` recommendation outright.

    The score card is deliberately left alone (grade "D" still stands — the
    weights are a verbatim relocation of the frontend's old `computeRating()`);
    what must not survive is the actionable claim that contradicts the activity
    timestamp shown beside it."""
    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session, created_at=NOW - timedelta(days=90))

    # 16 published lessons, 1 completed -> 6% completion, matching the real
    # account's ratio. Without a large denominator the completion term is not
    # small enough to reproduce grade "D" at all.
    lessons = [_lesson(db_session) for _ in range(16)]
    db_session.add(LessonProgress(
        user_id=learner.id, lesson_id=lessons[0].id, completed=True,
        completed_at=NOW - timedelta(hours=20),
    ))
    # 2/3 correct ~ the real account's 66% accuracy.
    for correct in (True, True, False):
        db_session.add(ExerciseAttempt(
            user_id=learner.id, lesson_id=lessons[0].id, exercise_id=None,
            is_correct=correct, answer="a", created_at=NOW - timedelta(hours=20),
        ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert body["learning_progress"]["status"] == "in_progress"
    assert body["learning_progress"]["completion_pct"] == 6
    # The score is untouched by this fix — asserted so a future re-tuning of the
    # weights can't quietly make this test pass for the wrong reason (i.e. by
    # lifting the learner out of "D" instead of by the veto).
    assert body["engagement"]["grade"] == "D"
    assert body["recommendation"]["action"] == "none"
    assert body["recommendation"]["reason"] is None


def test_report_requires_admin(db_session, client):
    learner = _make_user(db_session)
    headers = _login_headers(client, learner.email)
    resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert resp.status_code == 403


def test_report_unknown_user_404s(db_session, client):
    admin = _make_user(db_session, role=UserRole.admin)
    headers = _login_headers(client, admin.email)
    resp = client.get(f"/api/v1/admin/users/{uuid.uuid4()}/report", headers=headers)
    assert resp.status_code == 404


# ── admin-active-learners-drilldown: current_lesson agrees with the list ────

def test_report_current_lesson_matches_active_learners_list(db_session, client):
    """The spec's 'list and detail page agree' scenario — both read the same
    shared analytics_metrics_service.current_lesson_for_users, so a learner's
    current_lesson must be field-for-field identical whether fetched from the
    list endpoint or their own report."""
    from app.domains.community.models.activity import LessonTimeSpent

    admin = _make_user(db_session, role=UserRole.admin)
    learner = _make_user(db_session)
    lesson = _lesson(db_session)

    db_session.add(LessonProgress(user_id=learner.id, lesson_id=lesson.id, completed=False))
    db_session.add(LessonTimeSpent(
        user_id=learner.id, lesson_id=lesson.id, total_seconds=90, last_heartbeat_at=NOW,
    ))
    # Give the learner SOME active signal so they appear in the active-learners
    # list too (an in-progress-only lesson with no attempt/completion/challenge
    # doesn't satisfy the canonical active-learner definition on its own).
    db_session.add(ExerciseAttempt(
        user_id=learner.id, exercise_id=None, lesson_id=lesson.id,
        is_correct=True, answer="a", created_at=NOW,
    ))
    db_session.commit()

    headers = _login_headers(client, admin.email)

    report_resp = client.get(f"/api/v1/admin/users/{learner.id}/report", headers=headers)
    assert report_resp.status_code == 200, report_resp.text
    report_current_lesson = report_resp.json()["current_lesson"]

    list_resp = client.get("/api/v1/admin/analytics/active-learners", headers=headers)
    assert list_resp.status_code == 200, list_resp.text
    list_row = next(r for r in list_resp.json()["items"] if r["user_id"] == str(learner.id))

    assert report_current_lesson is not None
    assert report_current_lesson == list_row["current_lesson"]
