# Praxis924 — POST /users/me/onboarding/reset: re-ask onboarding, never lose evidence.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The line this endpoint draws, pinned in both directions.

Onboarding ANSWERS are re-askable; learner EVIDENCE is not. A reset that also cleared
attempts or `learner_skill_state` would silently destroy the very thing that makes the second
journey shorter than the first — and it would do it quietly, because nothing on screen shows
mastery disappearing until a path is rebuilt and comes back longer.

So every test here asserts BOTH halves: what was cleared, and what survived.
"""
import uuid
from datetime import datetime, timezone

from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.goal import GoalTarget
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import onboarding_state
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 8, 20, tzinfo=timezone.utc)
PASSWORD = "strongPassword123!"
JD = """Backend Engineer (Python/FastAPI)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _onboarded_learner(db) -> User:
    u = User(
        email=f"reset-{_sfx()}@ex.com", password_hash=get_password_hash(PASSWORD),
        full_name="L", experience_level=ExperienceLevel.fresher, target_role="Backend Engineer",
        goal="interview_prep", learning_track="python", weekly_commitment="4_6_hrs",
        onboarding_completed=True, roadmap_data='{"weeks": []}',
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _headers(client, user) -> dict:
    resp = client.post("/api/v1/auth/token", json={"email": user.email, "password": PASSWORD})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _curriculum(db):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Web", slug=f"web-{s}", kind="specialization")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name="REST", slug=f"rest-{s}")
    db.add(fw)
    db.commit()
    skill = skill_repository.upsert_canonical_skill(
        db, slug="http-api-design", name="HTTP API Design", description="HTTP API Design")
    lesson = ContentItem(framework_id=fw.id, title="Designing Endpoints",
                         slug=f"designing-endpoints-{s}", status=ContentStatus.published)
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", skill_id=skill.id)
    db.add(ex)
    db.commit()
    db.refresh(ex)
    return skill, lesson, ex


def _earn_evidence(db, user, skill, ex):
    """Evidence the supported way: a real attempt row plus ADR 0019's single writer."""
    db.add(ExerciseAttempt(user_id=user.id, exercise_id=ex.id, is_correct=True))
    for i in range(6):
        mastery_repository.apply_attempt_evidence(
            db, user_id=user.id, skill_id=skill.id, correct=True, at=NOW,
            is_first_attempt_on_item=(i == 0),
        )
    db.commit()


def test_reset_clears_onboarding_answers_and_archives_the_active_goal(db_session, client):
    skill, _lesson, ex = _curriculum(db_session)
    user = _onboarded_learner(db_session)
    _earn_evidence(db_session, user, skill, ex)
    goal_a = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title="Goal A")

    resp = client.post("/api/v1/users/me/onboarding/reset", headers=_headers(client, user))
    assert resp.status_code == 200, resp.text
    db_session.refresh(user)

    # --- cleared -----------------------------------------------------------
    assert user.goal is None
    assert user.learning_track is None
    assert user.weekly_commitment is None
    assert user.experience_level is None      # a registration default is not an answer
    assert user.roadmap_data is None
    assert user.onboarding_completed is False
    assert onboarding_state.derive(db_session, user)["state"] == onboarding_state.NOT_STARTED
    assert goal_path_service.active_for_user(db_session, user.id) is None

    # --- preserved ---------------------------------------------------------
    assert db_session.query(ExerciseAttempt).filter(ExerciseAttempt.user_id == user.id).count() == 1
    state = db_session.query(LearnerSkillState).filter(
        LearnerSkillState.user_id == user.id, LearnerSkillState.skill_id == skill.id).first()
    assert state is not None and state.p_known > 0.5
    # The old target is history, not garbage.
    assert db_session.query(GoalTarget).filter(GoalTarget.id == goal_a.id).first().status == "archived"


def test_reset_then_new_goal_leaves_exactly_one_active_journey(db_session, client):
    """The loop the owner needs to repeat: redo onboarding, pick a different outcome, set a
    new goal — and never end up with two live journeys."""
    skill, _lesson, ex = _curriculum(db_session)
    user = _onboarded_learner(db_session)
    _earn_evidence(db_session, user, skill, ex)
    goal_a = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title="Goal A")

    client.post("/api/v1/users/me/onboarding/reset", headers=_headers(client, user))
    db_session.refresh(user)
    user.goal = "job_switch"                  # the learner answers onboarding again
    db_session.commit()

    goal_b = goal_path_service.create_from_jd(
        db_session, user_id=user.id, jd_text=JD, title="Goal B")

    active = db_session.query(GoalTarget).filter(
        GoalTarget.user_id == user.id, GoalTarget.status == "active").all()
    assert len(active) == 1 and active[0].id == goal_b.id
    assert db_session.query(GoalTarget).filter(GoalTarget.id == goal_a.id).first().status == "archived"
    assert goal_b.goal_type == "job_switch"   # the NEW outcome, not the reset one


def test_evidence_survives_the_reset_and_still_shortens_the_new_journey(db_session, client):
    """Why preserving evidence matters, stated as behaviour rather than as a row count: the
    skill proved before the reset must still be skipped in the journey built after it."""
    skill, _lesson, ex = _curriculum(db_session)
    user = _onboarded_learner(db_session)
    _earn_evidence(db_session, user, skill, ex)

    client.post("/api/v1/users/me/onboarding/reset", headers=_headers(client, user))

    goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="After")
    result = goal_path_service.build_path(db_session, goal=goal, now=NOW)

    statuses = {g["skill_slug"]: g["status"] for g in result["gaps"]}
    assert statuses[skill.slug] == "already_strong"
    assert result["summary"]["removed_lessons"] > 0
    assert any(i["skill_slug"] == skill.slug for i in result["skipped"])


def test_reset_is_scoped_to_the_calling_learner(db_session, client):
    """A global sweep over `status == "active"` would end every other learner's journey. The
    endpoint filters on user_id; this fails loudly if that filter is ever dropped."""
    _skill, _lesson, _ex = _curriculum(db_session)
    a = _onboarded_learner(db_session)
    b = _onboarded_learner(db_session)
    goal_b = goal_path_service.create_from_jd(db_session, user_id=b.id, jd_text=JD, title="B's goal")

    client.post("/api/v1/users/me/onboarding/reset", headers=_headers(client, a))
    db_session.refresh(b)

    assert db_session.query(GoalTarget).filter(GoalTarget.id == goal_b.id).first().status == "active"
    assert goal_path_service.active_for_user(db_session, b.id).id == goal_b.id
    # B's onboarding answers are untouched too.
    assert b.goal == "interview_prep"
    assert b.onboarding_completed is True


def test_reset_requires_authentication(db_session, client):
    resp = client.post("/api/v1/users/me/onboarding/reset")
    assert resp.status_code in (401, 403)
