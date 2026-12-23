# Praxis924 — onboarding finish: fast, once, readable (fix-first-learner-onboarding group 6).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""From the 2026-12-20 audit:

  F6: finishing onboarding with a JD took ~20 s. Part of it was the onboarding PATCH rebuilding
      the roadmap (with an LLM fallback) inside a profile write; part was a double submit
      extracting the JD twice.
  D8: the JD learner's goal was titled with a whole paragraph.

Rules:
  * a profile write never calls an LLM: a goal learner's track change only clears the
    roadmap; a never-had-a-goal learner gets a DB-only track rebuild;
  * the same intent returns the same goal (no archive, no second extraction);
  * a different intent replaces the goal;
  * a goal title is at most 80 characters, cut at a word boundary.
"""
import uuid

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.models.goal import GoalTarget
from app.domains.learning.services import goal_path_service as gps_module
from app.domains.learning.services.goal_path_service import goal_path_service, readable_title

PW = "strongPassword123!"
JD = ("We are hiring a Senior Backend Engineer who will build scalable Python services and own "
      "the data layer end to end. You will design REST APIs and write tests.")


def _sfx():
    return uuid.uuid4().hex[:8]


def _track(db):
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
    db.add(ContentItem(framework_id=fw.id, title="Lesson One", slug=f"l-{s}",
                       status=ContentStatus.published, order_index=0))
    db.commit()
    return tech


def _user(db, **kw):
    u = User(email=f"fin-{_sfx()}@ex.com", password_hash=get_password_hash(PW), full_name="F",
             target_role="Dev", experience_level=ExperienceLevel.fresher, **kw)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _auth(client, user):
    tok = client.post("/api/v1/auth/token", json={"email": user.email, "password": PW}).json()["access_token"]
    return {"Authorization": f"Bearer {tok}"}


# ── 6.2 ──────────────────────────────────────────────────────────────────────

def test_goal_learner_track_change_only_clears_the_roadmap(db_session, client, monkeypatch):
    from app.domains.learning.api import roadmap as roadmap_api

    def boom(*a, **k):
        raise AssertionError("a goal learner's profile write must not build a journey")

    tech = _track(db_session)
    user = _user(db_session, roadmap_data='{"weeks": [{"id": "old", "tasks": []}]}')
    db_session.add(GoalTarget(user_id=user.id, title="G", goal_type="interview_prep",
                              source_type="jd", source_text="x" * 40, status="active",
                              extracted_requirements=[]))
    db_session.commit()
    h = _auth(client, user)
    monkeypatch.setattr(roadmap_api, "_build_and_save_roadmap", boom)
    r = client.patch("/api/v1/users/me", json={"learning_track": tech.slug}, headers=h)
    assert r.status_code == 200, r.text
    db_session.refresh(user)
    assert user.roadmap_data is None


def test_legacy_track_change_rebuilds_without_any_llm(db_session, client, monkeypatch):
    from app.integrations.ai import llm_service as llm_mod

    def boom(*a, **k):
        raise AssertionError("no LLM in a profile write")

    monkeypatch.setattr(llm_mod.llm_service, "generate_roadmap", boom)
    tech = _track(db_session)
    # A Profile track switch: this learner finished onboarding long before goals existed.
    user = _user(db_session, onboarding_completed=True)
    h = _auth(client, user)
    assert client.patch("/api/v1/users/me", json={"learning_track": tech.slug}, headers=h).status_code == 200
    weeks = client.get("/api/v1/roadmap", headers=h).json()
    assert weeks and weeks[0]["tasks"][0]["title"] == "Lesson One"


def test_track_picked_during_onboarding_does_not_make_the_learner_ready(db_session, client):
    """Walkthrough 10.2: picking a track mid-onboarding saved a track roadmap, so a learner
    who had answered every fact was `ready` before pressing Done, with no goal at all."""
    tech = _track(db_session)
    user = _user(db_session)
    h = _auth(client, user)
    for body in ({"goal": "skill_enhancement"}, {"learning_track": tech.slug},
                 {"weekly_commitment": "4_6_hrs"}):
        assert client.patch("/api/v1/users/me", json=body, headers=h).status_code == 200
    me = client.get("/api/v1/users/me", headers=h).json()
    assert me["onboarding_state"]["missing"] == []
    assert me["onboarding_state"]["state"] == "awaiting_roadmap"
    db_session.refresh(user)
    assert not user.roadmap_data


def test_archived_goal_learner_gets_no_track_roadmap(db_session, client):
    tech = _track(db_session)
    user = _user(db_session, learning_track=tech.slug)
    db_session.add(GoalTarget(user_id=user.id, title="Old", goal_type="interview_prep",
                              source_type="jd", source_text="x" * 40, status="archived",
                              extracted_requirements=[]))
    db_session.commit()
    assert client.get("/api/v1/roadmap", headers=_auth(client, user)).json() == []


# ── 6.3 ──────────────────────────────────────────────────────────────────────

def test_same_intent_returns_the_same_goal_without_extracting_again(db_session, monkeypatch):
    user = _user(db_session, goal="interview_prep")
    first = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="interview_prep", source_text=JD)

    def boom(*a, **k):
        raise AssertionError("the same intent must not extract the JD again")

    monkeypatch.setattr(gps_module.GoalPathService, "extract_requirements", boom)
    again = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="interview_prep", source_text="  " + JD + "\n")
    assert again.id == first.id and again.status == "active"
    assert db_session.query(GoalTarget).filter(GoalTarget.user_id == user.id).count() == 1


def test_same_technology_intent_returns_the_same_goal(db_session):
    tech = _track(db_session)
    user = _user(db_session, goal="skill_enhancement")
    a = goal_path_service.create_from_intent(db_session, user_id=user.id, goal_type="skill_enhancement",
                                             technology_slug=tech.slug)
    b = goal_path_service.create_from_intent(db_session, user_id=user.id, goal_type="skill_enhancement",
                                             technology_slug=tech.slug.upper())
    assert a.id == b.id


def test_a_different_intent_replaces_the_goal(db_session):
    tech = _track(db_session)
    user = _user(db_session, goal="interview_prep")
    a = goal_path_service.create_from_intent(db_session, user_id=user.id, goal_type="interview_prep",
                                             source_text=JD)
    b = goal_path_service.create_from_intent(db_session, user_id=user.id, goal_type="skill_enhancement",
                                             technology_slug=tech.slug)
    db_session.refresh(a)
    assert a.id != b.id and a.status == "archived" and b.status == "active"


def test_intent_writes_take_turns_per_learner_on_postgres():
    """Walkthrough 10.2: two Done requests at once made two active goals. On PostgreSQL the
    intent takes a per-learner advisory lock first; SQLite (one writer) needs none."""
    calls = []

    class _Session:
        def __init__(self, dialect):
            self._dialect = dialect

        def get_bind(self):
            return type("B", (), {"dialect": type("D", (), {"name": self._dialect})()})()

        def execute(self, stmt, params=None):
            calls.append((str(stmt), params))

    uid = uuid.uuid4()
    gps_module._serialize_goal_writes(_Session("sqlite"), uid)
    assert calls == []
    gps_module._serialize_goal_writes(_Session("postgresql"), uid)
    assert calls == [("SELECT pg_advisory_xact_lock(hashtext(:key))", {"key": f"goal-intent:{uid}"})]


# ── 6.4 ──────────────────────────────────────────────────────────────────────

def test_jd_goal_title_is_short_and_readable(db_session):
    user = _user(db_session, goal="interview_prep")
    goal = goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="interview_prep", source_text=JD)
    assert len(goal.title) <= 80
    assert not goal.title.endswith(("Engin", "serv"))      # never cut mid-word


def test_readable_title_rules():
    assert readable_title("Backend Engineer (Python/FastAPI)") == "Backend Engineer (Python/FastAPI)"
    assert readable_title("Data Engineer - Remote - we build pipelines for the largest retailers in the region") \
        == "Data Engineer"
    long = readable_title("word " * 40)
    assert len(long) <= 80 and long.endswith("\u2026") and "wor\u2026" not in long
    assert len(readable_title("x" * 200)) <= 80
