# Praxis924 — Journey Authority: the active goal owns the current journey.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""What these pin, and why each one exists as a test rather than a comment.

Measured in a real browser on 2026-08-20, before this slice: a learner whose active goal was
"Backend Engineer (REST / HTTP API design / error handling)" was shown a 110-lesson journey of
*Code Review, OOP, File I/O, mypy* — zero overlap with the goal. Archiving the goal did not
clear it either: re-picking a track during onboarding brought the same 110 lessons back while
`GET /goal-path/current` returned 404.

So every rule below is a defect that actually shipped, not a hypothetical:
  * the journey must follow the goal, and change when the goal changes;
  * no active goal must mean no journey — for a learner who has used goals;
  * a legacy learner who never had one must keep working;
  * Continue must not point outside the current journey;
  * Today's Mission must stay inside the goal's skill universe while Mentor OS still decides;
  * none of it may touch the learner's evidence.
"""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import current_journey, learner_state
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 8, 20, tzinfo=timezone.utc)

JD_BACKEND = """Backend Engineer (Python/FastAPI)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required.
"""
JD_FRONTEND = """Frontend Engineer

You will own UI Composition across the product.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db, *, track: str | None = None) -> User:
    u = User(email=f"ja-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev", learning_track=track)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _tech(db, slug_prefix="py"):
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"{slug_prefix}-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    return t, d


def _path_with_lessons(db, domain, name, titles) -> tuple[Framework, list[ContentItem]]:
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
    for l in lessons:
        db.refresh(l)
    return fw, lessons


def _world(db):
    """A technology with TWO learning paths: one the goal needs, one it does not. The second
    is the stand-in for "the other 100 lessons of the track"."""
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


def _exercise(db, lesson, skill_id) -> Exercise:
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", skill_id=skill_id)
    db.add(ex)
    db.commit()
    db.refresh(ex)
    return ex


def _demonstrate(db, user, skill_id, *, n=6):
    for i in range(n):
        mastery_repository.apply_attempt_evidence(
            db, user_id=user.id, skill_id=skill_id, correct=True, at=NOW,
            is_first_attempt_on_item=(i == 0))
    db.commit()


# --- 1 + 2. the goal owns the journey, and changing it changes the journey ----

def test_active_goal_supplies_the_journey_not_the_track(db_session):
    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    journey = current_journey.resolve(db_session, user, NOW)

    assert journey["kind"] == current_journey.KIND_GOAL
    names = {p["name"] for p in journey["paths"]}
    assert {"HTTP API Design", "Error Handling"} <= names
    # The rest of the track is NOT the journey — this is the 110-lesson defect.
    assert "Code Review" not in names
    on_journey = {str(x) for x in journey["lesson_ids"]}
    assert str(w["goal_lessons"][0].id) in on_journey
    assert str(w["other_lessons"][0].id) not in on_journey


def test_changing_the_goal_changes_the_journey(db_session):
    w = _world(db_session)
    ui = skill_repository.upsert_canonical_skill(
        db_session, slug="ui-composition", name="UI Composition", description="UI Composition")
    _tech_x, domain = _tech(db_session, "js")
    _fw, ui_lessons = _path_with_lessons(db_session, domain, "UI", ["Building Components"])
    skill_repository.tag_lesson_skill(db_session, content_item_id=ui_lessons[0].id, skill_id=ui.id)
    db_session.commit()

    user = _learner(db_session, track=w["tech"].slug)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")
    before = current_journey.resolve(db_session, user, NOW)

    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_FRONTEND, title="Frontend")
    after = current_journey.resolve(db_session, user, NOW)

    assert {p["name"] for p in before["paths"]} != {p["name"] for p in after["paths"]}
    assert "UI Composition" in {p["name"] for p in after["paths"]}
    assert after["title"] == "Frontend"


# --- 3 + 4. no goal means no journey (for a learner who has used goals) -------

def test_no_active_goal_means_no_journey(db_session):
    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")
    goal.status = "archived"          # what Redo onboarding does
    db_session.commit()

    journey = current_journey.resolve(db_session, user, NOW)

    assert journey["kind"] == current_journey.KIND_NONE
    assert journey["paths"] == []


def test_redo_onboarding_does_not_resurrect_the_track_journey(db_session, client):
    """The exact browser-observed defect: after the reset the learner re-picks a track, and
    the old track journey came back even though they had no active goal."""
    from app.core.security import get_password_hash

    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    user.password_hash = get_password_hash("strongPassword123!")
    user.goal, user.weekly_commitment = "interview_prep", "4_6_hrs"
    db_session.commit()
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    tok = client.post("/api/v1/auth/token",
                      json={"email": user.email, "password": "strongPassword123!"}).json()["access_token"]
    client.post("/api/v1/users/me/onboarding/reset", headers={"Authorization": f"Bearer {tok}"})
    db_session.refresh(user)

    # …and now they answer onboarding again, picking the SAME track.
    user.learning_track = w["tech"].slug
    db_session.commit()

    journey = current_journey.resolve(db_session, user, NOW)
    assert journey["kind"] == current_journey.KIND_NONE
    assert journey["paths"] == [], "a learner with no active goal must not get the track journey"


# --- 5. Continue may not point outside the journey ----------------------------

def test_continue_cannot_surface_a_lesson_outside_the_current_goal_path(db_session):
    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")
    journey = current_journey.resolve(db_session, user, NOW)

    assert current_journey.is_on_journey(journey, w["goal_lessons"][0].id) is True
    assert current_journey.is_on_journey(journey, w["other_lessons"][0].id) is False

    state = learner_state.state(db_session, user)
    current = (state["resume"] or {}).get("current_lesson")
    if current:
        assert current_journey.is_on_journey(journey, (current.get("lesson") or {}).get("id"))


# --- 6. Mission stays inside the goal universe, planner still decides ---------

def test_todays_mission_is_scoped_to_the_goal_skill_universe(db_session):
    """The learner has evidence on an OUT-OF-GOAL skill (the browser run planned 'Effective
    Code Review Practices' for a Backend Engineer). The planner must no longer consider it."""
    from app.domains.learning.services.planner_service import planner_service

    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    _demonstrate(db_session, user, w["review"].id, n=2)     # history: out-of-goal
    _demonstrate(db_session, user, w["api"].id, n=2)        # history: in-goal
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    candidates = {s.slug for s in planner_service._candidate_skills(db_session, user.id)}

    assert "code-review" not in candidates
    assert candidates, "scoping must narrow the universe, never empty it"


def test_planner_universe_is_unchanged_without_an_active_goal(db_session):
    """Fail open: a learner with no goal plans exactly as they did before goals existed."""
    from app.domains.learning.services.planner_service import planner_service

    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    _demonstrate(db_session, user, w["review"].id, n=2)

    candidates = {s.slug for s in planner_service._candidate_skills(db_session, user.id)}

    assert "code-review" in candidates


# --- 7 + 8 + 9. evidence intact, legacy learners fine, dedupe holds -----------

def test_evidence_and_progress_are_untouched_by_journey_resolution(db_session):
    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    ex = _exercise(db_session, w["goal_lessons"][0], w["api"].id)
    db_session.add(ExerciseAttempt(user_id=user.id, exercise_id=ex.id, is_correct=True))
    _demonstrate(db_session, user, w["api"].id)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    current_journey.resolve(db_session, user, NOW)
    learner_state.state(db_session, user)

    assert db_session.query(ExerciseAttempt).filter(ExerciseAttempt.user_id == user.id).count() == 1
    st = db_session.query(LearnerSkillState).filter(
        LearnerSkillState.user_id == user.id, LearnerSkillState.skill_id == w["api"].id).first()
    assert st is not None and st.p_known > 0.5


def test_legacy_learner_without_any_goal_keeps_the_track_journey(db_session):
    """Deploy-day safety: a learner who has never used goals must not lose their route."""
    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)

    journey = current_journey.resolve(db_session, user, NOW)

    assert journey["kind"] == current_journey.KIND_LEGACY
    assert {p["name"] for p in journey["paths"]} == {"REST APIs", "Code Review"}


def test_goal_journey_never_repeats_a_lesson(db_session):
    """The dedupe from the Goal Engine must survive the journey projection."""
    w = _world(db_session)
    # One lesson that evidences BOTH required skills.
    skill_repository.tag_lesson_skill(
        db_session, content_item_id=w["goal_lessons"][0].id, skill_id=w["err"].id)
    db_session.commit()
    user = _learner(db_session, track=w["tech"].slug)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    journey = current_journey.resolve(db_session, user, NOW)

    ids = [str(x) for x in journey["lesson_ids"]]
    assert len(ids) == len(set(ids))


def test_state_reports_which_kind_of_journey_it_is(db_session):
    """A surface must not have to infer "set a goal" from an empty list — an empty list is
    also what a brand-new track looks like."""
    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    assert learner_state.state(db_session, user)["current_journey"]["kind"] == current_journey.KIND_LEGACY

    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")
    st = learner_state.state(db_session, user)
    assert st["current_journey"]["kind"] == current_journey.KIND_GOAL
    assert st["current_journey"]["title"] == "Backend"


def test_changing_the_goal_invalidates_todays_cached_mission(db_session):
    """Today's Mission is cached per UTC day (deliberately stable so it does not churn under
    the learner). Without invalidation, setting a new goal left yesterday's destination on
    the dashboard — observed in the browser as a Backend-Engineer learner still being told to
    do 'Effective Code Review Practices'."""
    from app.domains.learning.models.learner_daily_plan import LearnerDailyPlan
    from app.domains.learning.services.planner_service import planner_service

    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    _demonstrate(db_session, user, w["review"].id, n=2)
    planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert db_session.query(LearnerDailyPlan).filter(LearnerDailyPlan.user_id == user.id).count() >= 1

    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    today = datetime.now(timezone.utc).date()
    stale = db_session.query(LearnerDailyPlan).filter(
        LearnerDailyPlan.user_id == user.id, LearnerDailyPlan.plan_date == today).count()
    assert stale == 0, "today's cached plan must be dropped when the goal changes"


def test_mission_recommendations_never_leave_the_goal_universe(db_session):
    """Observed by the owner: the dashboard kept recommending "Effective Code Review Practices"
    to a learner whose goal was Backend Engineer. Item 1 was already gated on the journey, but
    items 2-3 came from `track_scope` — in-track, and unrelated to the destination."""
    from app.domains.learning.services.mission_composer import mission_composer

    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    _demonstrate(db_session, user, w["review"].id, n=3)     # history on an out-of-goal skill
    _demonstrate(db_session, user, w["api"].id, n=1)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    mission = mission_composer.compose(db_session, user, NOW)

    titles = " ".join(i.title for i in mission.items)
    assert "Code Review" not in titles, f"out-of-goal recommendation leaked: {titles}"


def test_unattributed_recommendation_does_not_bypass_goal_scope(db_session, monkeypatch):
    """The 2026-08-27 incident: a redone Interview Prep learner's journey chapter showed
    'Response Modeling' and 'Effective Code Review Practices' under a goal that needed
    neither. Root cause: `_in_universe`'s "an unattributed recommendation is never
    suppressed" rule was copied from `track_scope` (safe there — a track has no boundary to
    cross) straight onto goal scope (unsafe — a goal IS a boundary). A recommendation with no
    skill attached cannot be verified as goal-relevant and must be dropped for a goal-first
    learner, not defaulted to allowed."""
    from app.domains.mentor.services import observation_engine as obs
    from app.domains.learning.services.mission_composer import mission_composer

    w = _world(db_session)
    user = _learner(db_session, track=w["tech"].slug)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")

    class _Because:
        statement_seed = "general suggestion"

    class _UnattributedRec:
        action, label = "practice_skill", "Response Modeling"
        skill_id, skill_name = None, None
        est_minutes, because = 10, [_Because()]

    monkeypatch.setattr(obs, "recommendations", lambda db, uid, now: [_UnattributedRec()])

    mission = mission_composer.compose(db_session, user, NOW)

    titles = " ".join(i.title for i in mission.items)
    assert "Response Modeling" not in titles, f"unattributed recommendation leaked: {titles}"


def test_reviews_are_scoped_to_the_goal_not_the_empty_track(db_session):
    """The 2026-08-27 incident, second half: a role goal (Interview Prep, Job Switch,
    Certification) never sets `learning_track` — so `_track_lesson_ids(db, "")` returned
    `None` ("do not scope"), and review items 4+ read that as "show reviews from every track
    this learner has ever touched". A learner who redid onboarding from Skill Enhancement
    into Interview Prep, with an old FastAPI lesson due for review, saw that old lesson
    resurface under their NEW goal's journey chapter. Reviews must scope to the goal's own
    lesson set instead, exactly like the Continue-card gate already does."""
    from datetime import date

    from app.domains.learning.models.progress import ReviewSchedule
    from app.domains.learning.services.mission_composer import mission_composer

    w = _world(db_session)
    # A role goal: NO learning_track, matching how onboarding actually creates one.
    user = _learner(db_session, track=None)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD_BACKEND, title="Backend")
    # A review due on a lesson OUTSIDE the goal (the stand-in for "old Code Review path").
    db_session.add(ReviewSchedule(
        user_id=user.id, lesson_id=w["other_lessons"][0].id,
        interval_index=1, next_review_date=date(2026, 8, 19)))
    db_session.commit()

    mission = mission_composer.compose(db_session, user, NOW)

    titles = " ".join(i.title for i in mission.items)
    assert "Effective Code Review Practices" not in titles, f"out-of-goal review leaked: {titles}"


def test_mission_surfaces_a_content_gap_when_that_is_the_only_work_left(db_session):
    """STEP 11 (owner, 2026-09-02): `_goal_next_non_lesson_act`'s own docstring has always
    said "(validate / content gap)", but only `validate` was ever implemented — a goal whose
    ONLY remaining requirement is a content gap (no lesson exists yet) produced an EMPTY
    mission, i.e. silence. Silence reads as "nothing to do" to every downstream renderer
    (Dashboard, `/journey`'s chapter) when the honest state is "Praxis is still building
    this". A single required skill with NO lesson tagged to it — the whole goal is a
    content gap — must still produce a real item 1."""
    from app.domains.learning.services.mission_composer import mission_composer

    user = _learner(db_session, track=None)
    gap_skill = skill_repository.upsert_canonical_skill(
        db_session, slug="agentic-orchestration", name="Agentic Orchestration",
        description="Agentic Orchestration")
    db_session.commit()
    goal_path_service.create_from_jd(
        db_session, user_id=user.id,
        jd_text="Staff Engineer\n\nYou will own Agentic Orchestration end to end.",
        title="Staff Engineer")

    mission = mission_composer.compose(db_session, user, NOW)

    assert mission.items, "a content-gap-only goal must not produce an empty (silent) mission"
    item1 = mission.items[0]
    assert item1.act == "content_gap"
    assert item1.title == gap_skill.name
    assert item1.lesson_id == "", "a content gap has no lesson — must never claim one"
