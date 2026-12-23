# Praxis924 — one first step: the goal path is the authority (fix-first-learner-onboarding, group 5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""What these pin, from the first-learner audit of 2026-12-20.

  F1: a JD learner (no track) finished onboarding and the dashboard said `start_track`.
      The frontend maps that to /onboarding, and onboarding sent them straight back.
  F3: a Python fresher's dashboard pointed at a FastAPI lesson (domain order tie), while
      /goal started at Python basics and /roadmap had its own order. Three answers.

Rules:
  * with an active goal, `/learner/resume`, `/goal-path/current` and `/roadmap` name the
    SAME first lesson;
  * after a lesson is done, the goal path (not the track's sibling walk) says what next;
  * a ready learner never gets `start_track`; with no lesson to offer they get
    `empty_journey`;
  * the roadmap never comes from an LLM: no goal and no track lessons means no roadmap;
  * `JOURNEY_GOAL_AUTHORITY=false` restores the old track walk (the rollback switch).
"""
import uuid
from datetime import datetime, timezone

import pytest

from app.core.config import settings
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.api.roadmap import force_generate_roadmap, get_roadmap
from app.domains.learning.models.progress import LessonProgress
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import journey_authority as ja
from app.domains.learning.services import learner_state, onboarding_state
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db, *, goal: str, track: str | None = None) -> User:
    u = User(email=f"ga-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev",
             goal=goal, learning_track=track, weekly_commitment="2_3_hrs")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _path(db, domain, name, titles) -> list[ContentItem]:
    fw = Framework(domain_id=domain.id, name=name, slug=f"{name.lower().replace(' ', '-')}-{_sfx()}")
    db.add(fw)
    db.commit()
    lessons = []
    for i, title in enumerate(titles):
        lesson = ContentItem(framework_id=fw.id, title=title, slug=f"l-{_sfx()}",
                             status=ContentStatus.published, order_index=i)
        db.add(lesson)
        lessons.append(lesson)
    db.commit()
    for lesson in lessons:
        db.refresh(lesson)
    return lessons


def _python_world(db):
    """A track whose canonical walk starts at FastAPI (domain order 0) while the skill graph
    says Python basics come first. That is the audit's F3 in miniature."""
    s = _sfx()
    tech = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(tech)
    db.commit()
    web = Domain(technology_id=tech.id, name="Web", slug=f"web-{s}", kind="core", order_index=0)
    core = Domain(technology_id=tech.id, name="Core", slug=f"core-{s}", kind="core", order_index=1)
    db.add_all([web, core])
    db.commit()
    fastapi_lessons = _path(db, web, "FastAPI", ["FastAPI Intro"])
    basics = _path(db, core, "Python Basics", ["Getting Started", "Variables", "Loops"])

    python = skill_repository.upsert_canonical_skill(
        db, slug=f"python-{s}", name=f"Python {s}", description="Python")
    fastapi = skill_repository.upsert_canonical_skill(
        db, slug=f"fastapi-{s}", name=f"FastAPI {s}", description="FastAPI")
    skill_repository.add_prerequisite(db, skill_id=fastapi.id, prerequisite_id=python.id)
    for lesson in basics:
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=python.id)
    skill_repository.tag_lesson_skill(db, content_item_id=fastapi_lessons[0].id, skill_id=fastapi.id)
    db.commit()
    return {"tech": tech, "basics": basics, "fastapi": fastapi_lessons}


def _fresher_with_goal(db, w) -> User:
    user = _learner(db, goal="skill_enhancement", track=w["tech"].slug)
    goal_path_service.create_from_intent(
        db, user_id=user.id, goal_type="skill_enhancement", technology_slug=w["tech"].slug)
    return user


def _first_goal_lesson(db, user) -> str:
    goal = goal_path_service.active_for_user(db, user.id)
    path = goal_path_service.build_path(db, goal=goal, now=NOW)["path"]
    return next(i["lesson_id"] for i in path if i["action"] == "learn")


def _complete(db, user, lesson):
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=True,
                          completed_at=datetime.now(timezone.utc)))
    db.commit()


@pytest.fixture
def goal_authority(monkeypatch):
    monkeypatch.setattr(settings, "JOURNEY_GOAL_AUTHORITY", True)


# ── 5.6: one first lesson everywhere ────────────────────────────────────────────

def test_fresher_resume_goal_path_and_roadmap_agree_on_the_first_lesson(db_session, goal_authority):
    w = _python_world(db_session)
    user = _fresher_with_goal(db_session, w)

    first = _first_goal_lesson(db_session, user)
    assert first == str(w["basics"][0].id), "the skill graph puts Python basics first"

    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["act"] == ja.READ_LESSON
    assert r["next_action"]["lesson_id"] == first
    assert r["current_lesson"]["lesson"]["id"] == first

    weeks = force_generate_roadmap(current_user=user, db=db_session)
    assert weeks[0]["tasks"][0]["lesson_id"] == first
    assert all(t.get("lesson_id") for wk in weeks for t in wk["tasks"]), \
        "every roadmap task is a lesson Praxis can open"
    # 2_3_hrs = 2 lessons a week, so 4 goal lessons make 2 weeks.
    assert [len(wk["tasks"]) for wk in weeks] == [2, 2]
    assert get_roadmap(current_user=user, db=db_session)[0]["tasks"][0]["lesson_id"] == first

    state = learner_state.state(db_session, user)
    assert state["resume"]["next_action"]["lesson_id"] == first


def test_after_a_lesson_the_goal_path_says_what_is_next(db_session, goal_authority):
    w = _python_world(db_session)
    user = _fresher_with_goal(db_session, w)
    _complete(db_session, user, w["basics"][0])

    r = learner_state.resume(db_session, user.id)
    assert r["resume_reason"] == "next_in_path"
    assert r["next_action"]["lesson_id"] == str(w["basics"][1].id)


def test_activity_off_the_goal_path_does_not_decide_the_next_step(db_session, goal_authority):
    w = _python_world(db_session)
    # A track learner who browsed FastAPI, then set a goal: the goal path wins.
    user = _fresher_with_goal(db_session, w)
    off = _path(db_session, db_session.query(Domain).filter(
        Domain.technology_id == w["tech"].id).first(), "Elsewhere", ["Untagged Lesson"])[0]
    db_session.add(LessonProgress(user_id=user.id, lesson_id=off.id, completed=False))
    db_session.commit()

    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["lesson_id"] == str(w["basics"][0].id)


# ── 5.2: a ready learner never gets start_track ─────────────────────────────────

def test_ready_jd_learner_with_no_lessons_gets_empty_journey_not_start_track(db_session, goal_authority):
    user = _learner(db_session, goal="interview_prep")
    goal_path_service.create_from_intent(
        db_session, user_id=user.id, goal_type="interview_prep",
        source_text="Quantum annealing researcher. Must know topological braid theory deeply.")

    assert onboarding_state.derive(db_session, user)["state"] == onboarding_state.READY
    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["act"] == ja.EMPTY_JOURNEY
    assert r["next_action"]["reason_code"] == ja.NO_LESSONS_FOR_GOAL
    assert force_generate_roadmap(current_user=user, db=db_session) == []
    db_session.refresh(user)
    assert user.roadmap_data is None


def test_unfinished_onboarding_still_gets_start_track(db_session, goal_authority):
    user = _learner(db_session, goal="skill_enhancement")   # no track, no goal yet
    assert onboarding_state.derive(db_session, user)["state"] != onboarding_state.READY
    assert learner_state.resume(db_session, user.id)["next_action"]["act"] == ja.START_TRACK


def test_authority_never_sends_a_ready_learner_to_onboarding():
    """Pure rule, no database: `track_start` + ready → empty_journey."""
    a = ja.for_journey({"resume_reason": "track_start"}, None, False, onboarding_ready=True)
    assert a.act == ja.EMPTY_JOURNEY
    a = ja.for_journey({"resume_reason": "track_start"}, None, False, onboarding_ready=False)
    assert a.act == ja.START_TRACK


# ── D5: ready = goal computed ───────────────────────────────────────────────────

def test_ready_needs_an_active_goal_not_a_legacy_roadmap(db_session, goal_authority):
    w = _python_world(db_session)
    user = _fresher_with_goal(db_session, w)
    user.roadmap_data = None
    db_session.commit()
    assert onboarding_state.derive(db_session, user)["state"] == onboarding_state.READY

    goal = goal_path_service.active_for_user(db_session, user.id)
    goal.status = "archived"
    db_session.commit()
    assert onboarding_state.derive(db_session, user)["state"] == onboarding_state.AWAITING_ROADMAP


def test_no_goal_and_no_track_lessons_means_no_roadmap_and_no_llm(db_session, goal_authority, monkeypatch):
    from app.integrations.ai import llm_service as llm_mod

    def boom(*a, **k):
        raise AssertionError("the roadmap must never call an LLM")

    monkeypatch.setattr(llm_mod.llm_service, "generate_roadmap", boom)
    user = _learner(db_session, goal="skill_enhancement", track="no-such-track")
    assert force_generate_roadmap(current_user=user, db=db_session) == []


# ── rollback switch ─────────────────────────────────────────────────────────────

def test_flag_off_restores_the_track_walk(db_session, monkeypatch):
    w = _python_world(db_session)
    user = _fresher_with_goal(db_session, w)
    monkeypatch.setattr(settings, "JOURNEY_GOAL_AUTHORITY", False)

    r = learner_state.resume(db_session, user.id)
    assert r["next_action"]["lesson_id"] == str(w["fastapi"][0].id)
