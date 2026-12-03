# Praxis924 — Lucy presence API (ADR 0020). Auth, dormant vs live, actionable focus.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
import uuid
from datetime import datetime, timezone

from app.core.security import get_password_hash
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, LessonLevel, ContentStatus
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import mastery_service as ms

API = "/api/v1"
PW = "strongPassword123!"


def _sfx():
    return uuid.uuid4().hex[:8]


def _user(db):
    u = User(email=f"api-{_sfx()}@ex.com", password_hash=get_password_hash(PW), full_name="API",
             experience_level=ExperienceLevel.fresher, target_role="Dev",
             email_verified=True, onboarding_completed=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _token(client, email):
    r = client.post(f"{API}/auth/token", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_presence_requires_auth(client):
    assert client.get(f"{API}/mentor/presence").status_code == 401


def test_presence_dormant_for_fresh_learner(client, db_session):
    u = _user(db_session)
    r = client.get(f"{API}/mentor/presence?surface=dashboard", headers=_token(client, u.email))
    assert r.status_code == 200
    d = r.json()
    assert d["warming_up"] is True
    assert d["today_focus"] == []


def test_presence_live_named_and_actionable(client, db_session):
    db = db_session
    u = _user(db)
    # a framework lesson that teaches a canonical skill the learner is weak on
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name="R", slug=f"r-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    # Must be PUBLISHED: _attach_lessons only surfaces published lessons (the draft-leak fix,
    # commit 8d02823) — a draft here leaves lesson_id empty and the "actionable" assert fails.
    lesson = ContentItem(framework_id=fw.id, title="Response Models Lesson", slug=f"l-{s}",
                         level=LessonLevel.basic, status=ContentStatus.published)
    db.add(lesson); db.commit(); db.refresh(lesson)
    skill = skills.upsert_canonical_skill(db, name="Response Modeling", slug=f"resp-{s}")
    skills.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
    # Recent + enough evidence so it classifies confidently WEAK (the API uses real `now`, so a
    # stale row would decay to low-certainty "unknown" → ON_TRACK → empty plan).
    db.add(LearnerSkillState(
        user_id=u.id, skill_id=skill.id, p_known=0.25, half_life_days=15.0,
        last_practiced_at=datetime.now(timezone.utc), attempts=8,
        first_try_correct=2, distinct_items=6, engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    )); db.commit()

    r = client.get(f"{API}/mentor/presence?surface=dashboard", headers=_token(client, u.email))
    assert r.status_code == 200
    d = r.json()
    assert d["warming_up"] is False
    assert d["today_focus"], d
    item = d["today_focus"][0]
    assert item["skill_name"] == "Response Modeling"          # named
    assert item["lesson_id"] == str(lesson.id)                # actionable
    assert item["lesson_title"] == "Response Models Lesson"


def test_unknown_surface_falls_back_to_dashboard(client, db_session):
    u = _user(db_session)
    r = client.get(f"{API}/mentor/presence?surface=bogus", headers=_token(client, u.email))
    assert r.status_code == 200
    assert r.json()["surface"] == "dashboard"
