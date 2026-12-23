# Praxis924 — onboarding progress survives a refresh; thin tracks are not offered
# (fix-first-learner-onboarding group 7).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""From the 2026-12-20 audit:

  F7: a pasted JD was lost on refresh (it lived only in React state).
  F8: a returning learner saw the welcome and language screens again.
  F5: AWS was offered as an onboarding track with one lesson.

Rules:
  * `onboarding_progress` is merged key by key on PATCH, never replaced;
  * the draft is capped at 20 000 characters;
  * redoing onboarding clears the draft but keeps the screens already seen;
  * the draft is in the learner's data export and is cleared by data deletion;
  * `?eligible_for=onboarding` lists only tracks with ≥ ONBOARDING_MIN_TRACK_LESSONS
    published lessons, and every learner listing carries `published_lesson_count`.
"""
import uuid

from app.core.config import settings
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User

PW = "strongPassword123!"
DRAFT = "We are hiring a backend engineer to build Python services and REST APIs. " * 2


def _sfx():
    return uuid.uuid4().hex[:8]


def _user(db):
    u = User(email=f"prog-{_sfx()}@ex.com", password_hash=get_password_hash(PW), full_name="P",
             target_role="Dev", experience_level=ExperienceLevel.fresher)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(client, user):
    tok = client.post("/api/v1/auth/token", json={"email": user.email, "password": PW}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


def _tech(db, lessons, draft_lessons=0):
    s = _sfx()
    tech = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(tech)
    db.commit()
    d = Domain(technology_id=tech.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name="Basics", slug=f"basics-{s}")
    db.add(fw)
    db.commit()
    for i in range(lessons):
        db.add(ContentItem(framework_id=fw.id, title=f"L{i}", slug=f"l{i}-{s}",
                           status=ContentStatus.published, order_index=i))
    for i in range(draft_lessons):
        db.add(ContentItem(framework_id=fw.id, title=f"D{i}", slug=f"d{i}-{s}",
                           status=ContentStatus.draft, order_index=lessons + i))
    db.commit()
    return tech


# ── 7.1 / 7.2 ────────────────────────────────────────────────────────────────

def test_progress_merges_key_by_key(db_session, client):
    user = _user(db_session)
    h = _auth(client, user)
    r = client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {"welcome_seen": True}})
    assert r.status_code == 200, r.text
    r = client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {"target_text_draft": DRAFT}})
    assert r.status_code == 200, r.text
    r = client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {"language_confirmed": True}})
    body = r.json()["onboarding_progress"]
    assert body == {"welcome_seen": True, "language_confirmed": True, "target_text_draft": DRAFT}
    # A refresh reads it back.
    assert client.get("/api/v1/users/me", headers=h).json()["onboarding_progress"]["target_text_draft"] == DRAFT


def test_other_profile_writes_leave_progress_alone(db_session, client):
    user = _user(db_session)
    h = _auth(client, user)
    client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {"target_text_draft": DRAFT}})
    client.patch("/api/v1/users/me", headers=h, json={"full_name": "New Name"})
    assert client.get("/api/v1/users/me", headers=h).json()["onboarding_progress"]["target_text_draft"] == DRAFT


def test_draft_over_20k_is_rejected(db_session, client):
    user = _user(db_session)
    h = _auth(client, user)
    r = client.patch("/api/v1/users/me", headers=h,
                     json={"onboarding_progress": {"target_text_draft": "x" * 20001}})
    assert r.status_code == 422


def test_unknown_progress_keys_are_not_stored(db_session, client):
    user = _user(db_session)
    h = _auth(client, user)
    client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {"step": 9, "welcome_seen": True}})
    assert client.get("/api/v1/users/me", headers=h).json()["onboarding_progress"] == {"welcome_seen": True}


def test_redo_clears_draft_and_keeps_screens_seen(db_session, client):
    user = _user(db_session)
    h = _auth(client, user)
    client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {
        "welcome_seen": True, "language_confirmed": True, "target_text_draft": DRAFT}})
    r = client.post("/api/v1/users/me/onboarding/reset", headers=h)
    assert r.status_code == 200, r.text
    prog = r.json()["onboarding_progress"]
    assert prog["target_text_draft"] == ""
    assert prog["welcome_seen"] is True and prog["language_confirmed"] is True


def test_draft_is_exported_and_deleted(db_session, client):
    user = _user(db_session)
    h = _auth(client, user)
    client.patch("/api/v1/users/me", headers=h, json={"onboarding_progress": {"target_text_draft": DRAFT}})
    exp = client.get("/api/v1/chat/me/export", headers=h)
    assert exp.status_code == 200, exp.text
    assert exp.json()["onboarding_progress"]["target_text_draft"] == DRAFT
    assert client.delete("/api/v1/chat/me/data", headers=h).status_code == 204
    assert client.get("/api/v1/users/me", headers=h).json()["onboarding_progress"]["target_text_draft"] == ""


# ── 7.5 ──────────────────────────────────────────────────────────────────────

def test_thin_track_is_hidden_from_onboarding(db_session, client):
    need = settings.ONBOARDING_MIN_TRACK_LESSONS
    thin = _tech(db_session, need - 1, draft_lessons=3)   # drafts never count
    full = _tech(db_session, need)
    every = {t["slug"]: t for t in client.get("/api/v1/content/technologies").json()}
    assert every[thin.slug]["published_lesson_count"] == need - 1
    assert every[full.slug]["published_lesson_count"] == need
    offered = {t["slug"] for t in client.get("/api/v1/content/technologies?eligible_for=onboarding").json()}
    assert full.slug in offered
    assert thin.slug not in offered


def test_threshold_comes_from_settings(db_session, client, monkeypatch):
    tech = _tech(db_session, 2)
    monkeypatch.setattr(settings, "ONBOARDING_MIN_TRACK_LESSONS", 2)
    offered = {t["slug"] for t in client.get("/api/v1/content/technologies?eligible_for=onboarding").json()}
    assert tech.slug in offered
