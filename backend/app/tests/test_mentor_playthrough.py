# Praxis924 — Mentor OS first real end-to-end playthrough (ADR 0018 Amendment 1 + ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The un-dormant proof: seed the REST APIs path's canonical skill graph, put a learner through
a realistic journey, and assert the WHOLE chain produces real output — not a warming-up shell:

    attempts → learner_skill_state → daily plan → continuity → Lucy presence (celebration + focus).

This is the deterministic engine proof (SQLite). "Living with Lucy" in the browser is the same
seed run against the dev DB with the FastAPI content imported.
"""
import uuid
from datetime import datetime, timedelta, timezone

from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType, LessonLevel
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.services import diagnosis_service as dx
from app.domains.learning.services import planner_service as pl
from app.domains.mentor.services.mentor_delivery import mentor_delivery, DASHBOARD
from app.scripts.seed_rest_api_skills import seed, CANONICAL

TODAY = datetime(2026, 6, 2, 12, tzinfo=timezone.utc)
YESTERDAY = TODAY - timedelta(days=1)

# The real REST APIs path (matches content_pool/python/fastapi).
_LESSONS = [
    ("request-bodies-with-pydantic", "Request Bodies with Pydantic"),
    ("creating-resources-post", "Creating Resources (POST)"),
    ("updating-resources-put-patch", "Updating Resources (PUT & PATCH)"),
    ("deleting-resources-delete", "Deleting Resources (DELETE)"),
    ("validation-response-models-error-handling", "Validation, Response Models & Error Handling"),
    ("complete-crud-api-review", "Complete CRUD API Review"),
]
# The multi-skill lesson's questions must carry the keywords the seed splits on.
_L4_QUESTIONS = [
    "How does response_model shape the output?", "What does response_model exclude?",
    "When is HTTPException raised for a 404?", "What triggers a 422 error?",
    "How do you validate a field constraint?", "Which validator enforces min length?",
    "What status code signals a validation error?", "How to raise an exception on bad input?",
    "How does the response shape differ from the model?", "What field validation applies here?",
]


def _sfx():
    return uuid.uuid4().hex[:8]


def _learner(db):
    u = User(email=f"pt-{_sfx()}@ex.com", password_hash="x", full_name="Playthrough Learner",
             experience_level=ExperienceLevel.fresher, target_role="Backend Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _build_rest_api_framework(db) -> Framework:
    s = _sfx()
    tech = Technology(name=f"Python-{s}", slug=f"python-{s}")
    db.add(tech); db.commit(); db.refresh(tech)
    dom = Domain(technology_id=tech.id, name=f"Web-{s}", slug=f"web-{s}", kind="specialization")
    db.add(dom); db.commit(); db.refresh(dom)
    fw = Framework(domain_id=dom.id, name="Building REST APIs with FastAPI",
                   slug="building-rest-apis-with-fastapi")
    db.add(fw); db.commit(); db.refresh(fw)

    for order, (lslug, title) in enumerate(_LESSONS):
        lesson = ContentItem(framework_id=fw.id, title=title, slug=lslug, level=LessonLevel.basic)
        db.add(lesson); db.commit(); db.refresh(lesson)
        for i in range(10):
            q = (_L4_QUESTIONS[i] if lslug == "validation-response-models-error-handling"
                 else f"{title}: question {i}?")
            db.add(Exercise(
                lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
                slot_key=f"mcq.std.{i:02d}", question=q, order_index=i,
            ))
        db.commit()
    return fw


def _attempt(db, user, skill_id, correct, at, is_challenge=False):
    mastery.apply_attempt_evidence(
        db, user_id=user.id, skill_id=skill_id, correct=correct, at=at, is_challenge=is_challenge,
    )


def test_first_end_to_end_playthrough(db_session):
    db = db_session
    fw = _build_rest_api_framework(db)

    # --- Seed the canonical skill graph + this framework's evidence -----------------
    nodes = seed(db, fw)
    assert set(nodes) == {slug for slug, *_ in CANONICAL}
    assert all(n.framework_id is None for n in nodes.values())          # all canonical (global)
    tagged = db.query(Exercise).filter(
        Exercise.skill_id.isnot(None),
        Exercise.lesson_id.in_(db.query(ContentItem.id).filter(ContentItem.framework_id == fw.id)),
    ).count()
    assert tagged == 60                                                 # every exercise is evidence

    user = _learner(db)
    im, http = nodes["input-modeling"].id, nodes["http-api-design"].id
    resp, err = nodes["response-modeling"].id, nodes["error-handling"].id
    rrd = nodes["rest-resource-design"].id

    # --- DAY 1 (yesterday): a real session -----------------------------------------
    for _ in range(4):
        _attempt(db, user, im, True, YESTERDAY)                         # input-modeling → strong
    _attempt(db, user, http, True, YESTERDAY, is_challenge=True)        # challenge pass → MILESTONE
    _attempt(db, user, http, True, YESTERDAY)
    for _ in range(3):
        _attempt(db, user, resp, False, YESTERDAY)                     # response-modeling → weak
    _attempt(db, user, err, False, YESTERDAY)                          # error-handling → weak/low-volume
    # rest-resource-design: deliberately untouched → the frontier.

    yplan = pl.planner_service.get_or_build_plan(db, user.id, YESTERDAY)
    assert yplan.items                                                 # a real plan existed yesterday

    # --- DAY 2 (today): come back -----------------------------------------------
    _attempt(db, user, im, True, TODAY)

    # === Assertions: the whole chain produced REAL output ==========================
    # 1) Real learner state — 4 skills touched, the frontier untouched.
    states = {s.skill_id for s in db.query(LearnerSkillState).filter(LearnerSkillState.user_id == user.id)}
    assert states == {im, http, resp, err}
    assert rrd not in states

    # 2) Prerequisite-first reasoning (the engine's crown jewel): the never-attempted capstone is
    #    NOT naively "go learn it" — it is diagnosed as blocked by a weak upstream prerequisite,
    #    so Mentor OS tells the learner to fix the root weakness before the capstone.
    assert dx.diagnosis_service.diagnose(db, user.id, rrd, TODAY).primary_type == dx.WEAK_PREREQUISITE

    # 3) A real, non-empty daily plan today.
    plan = pl.planner_service.get_or_build_plan(db, user.id, TODAY)
    assert plan.items and plan.est_minutes > 0

    # 4) Lucy's presence is REAL, not warming-up: focus + celebration + an ongoing thread.
    presence = mentor_delivery.get_presence(db, user.id, DASHBOARD, TODAY)
    assert presence.warming_up is False
    assert presence.today_focus                                        # today's focus rendered
    assert presence.lead == "celebration"                             # yesterday's milestone leads
    assert presence.continuity                                        # "we've been here before"
