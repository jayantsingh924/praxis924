# Praxis924 — GET /roadmap must not generate: an empty roadmap is a real state.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The bug this pins: onboarding reset could never stick.

`POST /users/me/onboarding/reset` sets `roadmap_data = NULL`, but `GET /roadmap` used to
build and PERSIST a roadmap whenever the column was empty. So the next page load recreated
one — a learner who had just archived their goal was handed a fresh route to a destination
they had not chosen, and the reset looked broken from the UI while the API had done its job.

Generation is an explicit act. Every real creation path already performs it (`/onboarding`
on completion, the track-reselect modal, the journey page's Rebuild) via
`POST /roadmap/generate`, so removing it from the READ costs nothing.
"""
import json
import uuid

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User

PASSWORD = "strongPassword123!"


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _track_with_lessons(db) -> Technology:
    s = _sfx()
    tech = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(tech)
    db.commit()
    domain = Domain(technology_id=tech.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(domain)
    db.commit()
    fw = Framework(domain_id=domain.id, name="Basics", slug=f"basics-{s}")
    db.add(fw)
    db.commit()
    for i in range(3):
        db.add(ContentItem(framework_id=fw.id, title=f"Lesson {i}", slug=f"l{i}-{s}",
                           status=ContentStatus.published, order_index=i))
    db.commit()
    return tech


def _learner(db, *, track: str | None) -> User:
    u = User(
        email=f"rm-{_sfx()}@ex.com", password_hash=get_password_hash(PASSWORD), full_name="L",
        experience_level=ExperienceLevel.fresher, target_role="Dev",
        goal="skill_enhancement", learning_track=track, weekly_commitment="4_6_hrs",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _headers(client, user) -> dict:
    resp = client.post("/api/v1/auth/token", json={"email": user.email, "password": PASSWORD})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_get_roadmap_returns_empty_and_writes_nothing_when_there_is_none(db_session, client):
    tech = _track_with_lessons(db_session)
    user = _learner(db_session, track=tech.slug)
    assert user.roadmap_data is None

    resp = client.get("/api/v1/roadmap", headers=_headers(client, user))

    assert resp.status_code == 200
    assert resp.json() == []
    db_session.refresh(user)
    # The read must not have persisted anything — this is the half that made the reset leak.
    assert user.roadmap_data is None


def test_reset_stays_reset_across_repeated_reads(db_session, client):
    """The actual reported symptom: redo onboarding, then open the app a few times."""
    tech = _track_with_lessons(db_session)
    user = _learner(db_session, track=tech.slug)
    headers = _headers(client, user)

    client.post("/api/v1/roadmap/generate", headers=headers)      # learner had a roadmap
    db_session.refresh(user)
    assert user.roadmap_data is not None

    client.post("/api/v1/users/me/onboarding/reset", headers=headers)
    for _ in range(3):
        assert client.get("/api/v1/roadmap", headers=headers).json() == []
    db_session.refresh(user)
    assert user.roadmap_data is None


def test_explicit_generate_still_builds_and_persists(db_session, client):
    """Generation did not move — it just stopped happening as a side effect of reading."""
    tech = _track_with_lessons(db_session)
    user = _learner(db_session, track=tech.slug)
    headers = _headers(client, user)

    weeks = client.post("/api/v1/roadmap/generate", headers=headers).json()

    assert isinstance(weeks, list) and weeks
    db_session.refresh(user)
    assert user.roadmap_data is not None
    # …and the read now returns what generation stored, unchanged.
    assert client.get("/api/v1/roadmap", headers=headers).json() == weeks


def test_existing_roadmap_is_still_repaired_when_stale(db_session, client):
    """Rebuilding STALE data is repairing something the learner asked for, and must keep
    working — only inventing a roadmap from nothing was removed."""
    tech = _track_with_lessons(db_session)
    user = _learner(db_session, track=tech.slug)
    headers = _headers(client, user)
    user.roadmap_data = json.dumps({"_track_slug": "some-other-track", "weeks": []})
    db_session.commit()

    weeks = client.get("/api/v1/roadmap", headers=headers).json()

    assert weeks, "a roadmap saved for a different track should be rebuilt, not returned"
    db_session.refresh(user)
    assert json.loads(user.roadmap_data)["_track_slug"] == tech.slug
