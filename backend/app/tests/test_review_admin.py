# Praxis924 — tests for the admin lesson-quality review-run API:
# list / status-patch / manual-trigger happy paths + admin-only access.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# No LLM key reaches this in-process SQLite run, so the manual-trigger endpoint
# uses `review_lesson`'s deterministic dev fallback (all scores 8) — a path CI
# can reliably assert on.

import pytest

from app.tests._factory import core_domain

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.repositories.review_repository import review_repository
from app.domains.curriculum.services.lesson_review import compute_review
from app.integrations.ai.llm_service import llm_service


@pytest.fixture(autouse=True)
def force_dev_fallback_llm(monkeypatch):
    monkeypatch.setattr(llm_service, "nvidia_key", "")
    monkeypatch.setattr(llm_service, "groq_key", "")
    monkeypatch.setattr(llm_service, "gemini_key", "")
    monkeypatch.setattr(llm_service, "hf_token", "")
    monkeypatch.setattr(llm_service, "provider", None)


def _make_user(db_session, *, email, role=UserRole.user):
    user = User(
        email=email, password_hash=get_password_hash("strongPassword123!"),
        full_name="U", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=role, is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _login_headers(client, email):
    resp = client.post("/api/v1/auth/token", json={"email": email, "password": "strongPassword123!"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_lesson(db_session, *, slug="rev"):
    tech = Technology(name="Python", slug=f"python-{slug}")
    db_session.add(tech)
    db_session.commit()
    fw = Framework(domain_id=core_domain(db_session, tech).id, name="Basics", slug=f"basics-{slug}")
    db_session.add(fw)
    db_session.commit()
    lesson = ContentItem(framework_id=fw.id, title="Intro", slug=slug)
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)
    return lesson


def test_list_review_runs_returns_history_newest_first(client, db_session):
    _make_user(db_session, email="rev-admin1@x.com", role=UserRole.admin)
    headers = _login_headers(client, "rev-admin1@x.com")
    lesson = _make_lesson(db_session, slug="rev1")
    result = compute_review(lesson)
    review_repository.save(db_session, lesson_id=lesson.id, generation_run_id=None, result=result)
    review_repository.save(db_session, lesson_id=lesson.id, generation_run_id=None, result=result)

    resp = client.get(f"/api/v1/admin/content/{lesson.id}/review-runs", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    assert body[0]["overall_score"] == pytest.approx(8.0)
    assert body[0]["status"] == "open"


def test_manual_trigger_creates_a_run(client, db_session):
    _make_user(db_session, email="rev-admin2@x.com", role=UserRole.admin)
    headers = _login_headers(client, "rev-admin2@x.com")
    lesson = _make_lesson(db_session, slug="rev2")

    resp = client.post(f"/api/v1/admin/content/{lesson.id}/review-runs", headers=headers)
    assert resp.status_code == 201
    assert resp.json()["generation_run_id"] is None
    assert review_repository.list_for_lesson(db_session, lesson.id)


def test_patch_status_updates_triage(client, db_session):
    _make_user(db_session, email="rev-admin3@x.com", role=UserRole.admin)
    headers = _login_headers(client, "rev-admin3@x.com")
    lesson = _make_lesson(db_session, slug="rev3")
    run = review_repository.save(
        db_session, lesson_id=lesson.id, generation_run_id=None, result=compute_review(lesson),
    )

    resp = client.patch(
        f"/api/v1/admin/content/{lesson.id}/review-runs/{run.id}",
        json={"status": "dismissed"}, headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "dismissed"


def test_patch_rejects_invalid_status(client, db_session):
    _make_user(db_session, email="rev-admin4@x.com", role=UserRole.admin)
    headers = _login_headers(client, "rev-admin4@x.com")
    lesson = _make_lesson(db_session, slug="rev4")
    run = review_repository.save(
        db_session, lesson_id=lesson.id, generation_run_id=None, result=compute_review(lesson),
    )
    resp = client.patch(
        f"/api/v1/admin/content/{lesson.id}/review-runs/{run.id}",
        json={"status": "bogus"}, headers=headers,
    )
    assert resp.status_code == 422


def test_review_runs_require_admin(client, db_session):
    _make_user(db_session, email="rev-user@x.com", role=UserRole.user)
    headers = _login_headers(client, "rev-user@x.com")
    lesson = _make_lesson(db_session, slug="rev5")
    assert client.get(
        f"/api/v1/admin/content/{lesson.id}/review-runs", headers=headers
    ).status_code == 403
    assert client.post(
        f"/api/v1/admin/content/{lesson.id}/review-runs", headers=headers
    ).status_code == 403
