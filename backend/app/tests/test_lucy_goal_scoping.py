# Praxis924 — STEP 13: Lucy/Mentor must follow the SAME active Goal Path, never a second
# recommendation source. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""INSPECTED FIRST (owner instruction, 2026-09-04), before any implementation:

Traced every place Lucy assembles learner context / recommendations:
  1. `lucy_service.resolve_current_lesson_id` — the lesson Lucy assumes she is grounded in
     when a turn carries no explicit scope. Scopes via `learner_state._track_lesson_ids`
     (`user.learning_track`) — the SAME "do not scope when track is empty" bug already found
     and fixed FOUR times this arc (Dashboard Continue card, Mentor Notes, mission_composer
     reviews, journey_scheduler reviews). Every role/JD goal has an empty `learning_track` by
     design (Pass 1), so this falls through to "most recently touched lesson across the
     learner's WHOLE history" for every such learner — a 5th instance of the identical bug.
  2. `lucy_service.build_mentor_observation_context` — reads `MentorObservation` DIRECTLY,
     bypassing `observation_engine.recommendations()`'s own goal-scoping wrapper
     (`mission_composer._in_universe`, Pass 6) entirely. An off-goal observation ("you keep
     missing Code Review") can enter Lucy's system prompt verbatim for a goal-first learner
     whose goal needs no such skill.
  3. `lucy_tools.find_practice_exercise` (no `lesson_id` argument — the model's own fallback
     path) — picks the learner's single most-recently-touched `LessonProgress` row, globally,
     no scoping of any kind.
  4. `lucy_tools.current_progress` — same unscoped "most recent lesson" fallback, PLUS reports
     raw `learning_track` (empty/misleading for a goal-first learner) and a platform-wide
     `lessons_completed` count (the exact "0/154 instead of 2/8 requirements" class Pass 11
     fixed on the Dashboard, present here independently).
  5. `lucy_tools.search_curriculum` — NOT changed. It searches the published catalogue on an
     EXPLICIT topic the learner asked about ("what do you have on React?"); that is a lookup
     tool, not a "what should I do next" recommendation, and goal-scoping a genuine curriculum
     search would make Lucy unable to answer a direct question about the wider library.

No new goal-path calculation is introduced anywhere in this file's fixes — every scoping
decision below reuses `current_journey.resolve()`, exactly like Dashboard/Journey/Mission
already do.
"""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.mentor.models.mentor_observation import MentorObservation
from app.domains.learning.models.progress import LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 9, 4, tzinfo=timezone.utc)

JD_BACKEND = """Backend Engineer (Python/FastAPI)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db, *, track: str | None = None) -> User:
    u = User(email=f"lucy-goal-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev", learning_track=track)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _tech(db):
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    return t, d


def _path_with_lessons(db, domain, name, titles):
    fw = Framework(domain_id=domain.id, name=name, slug=f"{name.lower().replace(' ', '-')}-{_sfx()}")
    db.add(fw)
    db.commit()
    lessons = []
    for i, title in enumerate(titles):
        l = ContentItem(framework_id=fw.id, title=title, slug=f"{title.lower().replace(' ', '-')}-{_sfx()}",
                        status=ContentStatus.published, order_index=i)
        db.add(l)
        lessons.append(l)
    db.commit()
    return fw, lessons


def _world(db):
    """A technology with TWO learning paths: one the goal needs (REST APIs), one it does
    not (Code Review) — the stand-in for "an old, now-irrelevant lesson"."""
    tech, domain = _tech(db)
    goal_fw, goal_lessons = _path_with_lessons(db, domain, "REST APIs", ["Designing Endpoints", "Handling Failures"])
    other_fw, other_lessons = _path_with_lessons(db, domain, "Code Review", ["Effective Code Review Practices"])

    api = skill_repository.upsert_canonical_skill(
        db, slug="http-api-design", name="HTTP API Design", description="HTTP API Design")
    err = skill_repository.upsert_canonical_skill(
        db, slug="error-handling", name="Error Handling", description="Error Handling")
    review = skill_repository.upsert_canonical_skill(
        db, slug="code-review", name="Code Review", description="Code Review")

    skill_repository.tag_lesson_skill(db, content_item_id=goal_lessons[0].id, skill_id=api.id)
    skill_repository.tag_lesson_skill(db, content_item_id=goal_lessons[1].id, skill_id=err.id)
    skill_repository.tag_lesson_skill(db, content_item_id=other_lessons[0].id, skill_id=review.id)
    db.commit()
    return {"tech": tech, "goal_lessons": goal_lessons, "other_lessons": other_lessons,
            "api": api, "err": err, "review": review}


def _touch(db, user, lesson, when):
    db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed=False, updated_at=when))
    db.commit()


# --- 1. resolve_current_lesson_id must not resurrect an off-goal lesson ------------------

def test_current_lesson_inference_ignores_an_off_goal_lesson_even_if_most_recent(db_session):
    """Scenario 3/4 (owner's list): previous Python/FastAPI evidence + a new JD that does not
    need it — Lucy's own lesson-grounding inference must not resurface it just because it is
    the most recently touched row overall."""
    from datetime import timedelta

    from app.domains.mentor.services.lucy_service import resolve_current_lesson_id

    w = _world(db_session)
    user = _learner(db_session, track=None)   # role goal: no learning_track, by design
    # Off-goal activity, MORE recent than anything on-goal.
    _touch(db_session, user, w["other_lessons"][0], NOW)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    resolved = resolve_current_lesson_id(db_session, user)

    # `resolved` may be a UUID object or a string depending on the caller's row shape —
    # comparing raw values silently passes for ANY value when the types differ (a UUID is
    # never `==` to a str), which would make this assertion true regardless of the actual
    # bug. Normalise both sides to string first.
    assert str(resolved) != str(w["other_lessons"][0].id), \
        "the off-goal lesson must not be inferred as the learner's current lesson"


def test_current_lesson_inference_prefers_an_on_goal_lesson_over_a_more_recent_off_goal_one(db_session):
    from datetime import timedelta

    from app.domains.mentor.services.lucy_service import resolve_current_lesson_id

    w = _world(db_session)
    user = _learner(db_session, track=None)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")
    _touch(db_session, user, w["goal_lessons"][0], NOW - timedelta(days=1))   # on-goal, older
    _touch(db_session, user, w["other_lessons"][0], NOW)                      # off-goal, newest

    resolved = resolve_current_lesson_id(db_session, user)

    assert str(resolved) == str(w["goal_lessons"][0].id), \
        "the on-goal lesson must win even though the off-goal one is more recent"


# --- 2. Lucy's mentor-observation grounding must be goal-scoped -------------------------

def _observation(db, user, *, skill, statement):
    db.add(MentorObservation(
        user_id=user.id, kind="weak_area", skill_id=skill.id, skill_name=skill.name,
        statement_seed=statement, confidence="high", evidence_refs=["x"],
        policy_version="v1", generated_at=NOW,
    ))
    db.commit()


def test_mentor_observation_grounding_excludes_an_off_goal_observation(db_session):
    """Scenario 3 (owner's list): an unresolved observation about a skill the ACTIVE goal
    does not need must never reach Lucy's system prompt — same rule
    `mission_composer._in_universe` already enforces for Dashboard/Journey recommendations."""
    from app.domains.mentor.services.lucy_service import build_mentor_observation_context

    w = _world(db_session)
    user = _learner(db_session, track=None)
    _observation(db_session, user, skill=w["review"], statement="You keep missing Code Review basics")
    _observation(db_session, user, skill=w["api"], statement="You keep missing HTTP API Design basics")
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    context = build_mentor_observation_context(db_session, user)

    assert "Code Review" not in context, f"off-goal observation leaked into Lucy's grounding: {context!r}"
    assert "HTTP API Design" in context, "the on-goal observation must still ground Lucy"


def test_mentor_observation_grounding_excludes_unattributed_observations_for_a_goal_first_learner(db_session):
    """Same rule as the mission_composer recommendation leak (Pass 6): an observation with NO
    skill_id cannot be verified as goal-relevant and must not be defaulted to allowed."""
    from app.domains.mentor.services.lucy_service import build_mentor_observation_context

    w = _world(db_session)
    user = _learner(db_session, track=None)
    db_session.add(MentorObservation(
        user_id=user.id, kind="weak_area", skill_id=None, skill_name="",
        statement_seed="General unattributed observation", confidence="high",
        evidence_refs=["x"], policy_version="v1", generated_at=NOW,
    ))
    db_session.commit()
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    context = build_mentor_observation_context(db_session, user)

    assert "General unattributed observation" not in context


# --- 3+4. lucy_tools: no stale off-goal lesson, no platform-wide progress count -----------

def test_current_progress_tool_does_not_report_an_off_goal_lesson_as_current(db_session):
    from app.domains.mentor.services.lucy_tools import build_tools

    w = _world(db_session)
    user = _learner(db_session, track=None)
    _touch(db_session, user, w["other_lessons"][0], NOW)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    tools = {t.name: t for t in build_tools(db_session, user)}
    result = tools["current_progress"].func()

    current = result.get("current_lesson") or {}
    assert current.get("title") != "Effective Code Review Practices", \
        f"an off-goal lesson must not be reported as the learner's current lesson: {result!r}"


def test_find_practice_exercise_tool_does_not_fall_back_to_an_off_goal_lesson(db_session):
    from app.domains.mentor.services.lucy_tools import build_tools

    w = _world(db_session)
    user = _learner(db_session, track=None)
    ex = Exercise(lesson_id=w["other_lessons"][0].id, exercise_type=ExerciseType.mcq, question="Q?")
    db_session.add(ex)
    db_session.commit()
    _touch(db_session, user, w["other_lessons"][0], NOW)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    tools = {t.name: t for t in build_tools(db_session, user)}
    # No lesson_id argument — the model's own "just give me something to practice" path.
    result = tools["find_practice_exercise"].func(lesson_id="")

    assert result.get("id") != str(ex.id), \
        "practice must not be pulled from a lesson outside the active goal"
