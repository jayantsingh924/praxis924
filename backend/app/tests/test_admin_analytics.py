# Praxis924 — GET /api/v1/admin/analytics/overview (canonical-analytics-events).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Pins the corrected `active_learners_7d` definition end-to-end through the actual endpoint —
not just the metrics-service unit tests — since this is the number an admin actually sees."""
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
from app.domains.community.models.activity import UserSession
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User, UserRole

NOW = datetime.now(timezone.utc)


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _make_user(db, *, role=UserRole.user) -> User:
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


def test_overview_active_learners_excludes_logins_only_includes_completions_only(db_session, client):
    admin = _make_user(db_session, role=UserRole.admin)
    login_only = _make_user(db_session)
    completions_only = _make_user(db_session)
    lesson = _lesson(db_session)

    db_session.add(UserSession(user_id=login_only.id, login_at=NOW, last_seen_at=NOW))
    db_session.add(LessonProgress(
        user_id=completions_only.id, lesson_id=lesson.id, completed=True, completed_at=NOW,
    ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/overview", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    # admin's own login (via _login_headers) also creates a session, but that alone
    # must not count it as active either — only `completions_only` should count here.
    assert body["engagement"]["active_learners_7d"] == 1


def test_overview_response_shape_is_unchanged(db_session, client):
    """The frontend reads these exact keys — the refactor must not change the shape."""
    admin = _make_user(db_session, role=UserRole.admin)
    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/overview", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    assert set(body.keys()) >= {
        "users", "content", "engagement", "signups_by_day", "activity_by_day",
        "logins_by_day", "top_lessons", "recent_users",
    }
    assert set(body["engagement"].keys()) == {
        "completions", "completions_7d", "attempts", "accuracy_pct",
        "active_learners_7d", "orphaned_attempts",
    }


def test_overview_requires_admin(db_session, client):
    learner = _make_user(db_session)
    headers = _login_headers(client, learner.email)
    resp = client.get("/api/v1/admin/analytics/overview", headers=headers)
    assert resp.status_code == 403
