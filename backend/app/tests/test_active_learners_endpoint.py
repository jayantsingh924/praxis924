# Praxis924 — GET /api/v1/admin/analytics/active-learners (admin-active-learners-drilldown).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import uuid
from datetime import datetime, timedelta, timezone

from app.core.security import get_password_hash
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


def test_active_learners_endpoint_lists_active_learners(db_session, client):
    admin = _make_user(db_session, role=UserRole.admin)
    active = _make_user(db_session)
    lesson = _lesson(db_session)
    db_session.add(LessonProgress(user_id=active.id, lesson_id=lesson.id, completed=True, completed_at=NOW))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/active-learners", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()

    ids = {row["user_id"] for row in body["items"]}
    assert str(active.id) in ids
    row = next(r for r in body["items"] if r["user_id"] == str(active.id))
    assert row["full_name"] == active.full_name
    assert row["current_lesson"] is None  # no LessonTimeSpent recorded — explicit absence


def test_active_learners_endpoint_excludes_logins_only(db_session, client):
    admin = _make_user(db_session, role=UserRole.admin)
    login_only = _make_user(db_session)  # just registered/logged in, no learning activity

    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/active-learners", headers=headers)
    assert resp.status_code == 200, resp.text
    ids = {row["user_id"] for row in resp.json()["items"]}
    assert str(login_only.id) not in ids


def test_active_learners_endpoint_pagination(db_session, client):
    admin = _make_user(db_session, role=UserRole.admin)
    for i in range(3):
        learner = _make_user(db_session)
        lesson = _lesson(db_session)
        db_session.add(LessonProgress(
            user_id=learner.id, lesson_id=lesson.id, completed=True,
            completed_at=NOW - timedelta(minutes=i),
        ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/active-learners", headers=headers, params={"limit": 2, "offset": 0})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert len(body["items"]) == 2
    assert body["total"] >= 3


def test_active_learners_endpoint_requires_admin(db_session, client):
    learner = _make_user(db_session)
    headers = _login_headers(client, learner.email)
    resp = client.get("/api/v1/admin/analytics/active-learners", headers=headers)
    assert resp.status_code == 403


def test_active_learners_endpoint_days_window(db_session, client):
    admin = _make_user(db_session, role=UserRole.admin)
    stale = _make_user(db_session)
    lesson = _lesson(db_session)
    db_session.add(LessonProgress(
        user_id=stale.id, lesson_id=lesson.id, completed=True,
        completed_at=NOW - timedelta(days=30),
    ))
    db_session.commit()

    headers = _login_headers(client, admin.email)
    resp = client.get("/api/v1/admin/analytics/active-learners", headers=headers, params={"days": 7})
    ids = {row["user_id"] for row in resp.json()["items"]}
    assert str(stale.id) not in ids

    resp2 = client.get("/api/v1/admin/analytics/active-learners", headers=headers, params={"days": 60})
    ids2 = {row["user_id"] for row in resp2.json()["items"]}
    assert str(stale.id) in ids2
