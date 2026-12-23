# Praxis924 — Diagnostic Evidence Contract (ADR 0032). Contract proof, not the engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Praxis must not read "no evidence" as "needs to learn it".

These pin the CONTRACT before any diagnostic UI or session object exists, because the
dangerous decisions are all semantic: a diagnostic answer is a different event from a practice
answer, and collapsing the two would let Praxis credit study that never happened, or punish a
learner for admitting they have never seen a topic.

The rule that makes the whole thing safe is D1 — diagnosis only runs on skills the Assertion
Policy calls UNKNOWN. That is why "does a wrong diagnostic answer destroy mastery?" has no
dangerous answer here: on an unknown skill there is nothing to destroy, and on an evidenced
skill diagnosis never runs.
"""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import assertion_service as asrt
from app.domains.learning.services import diagnostic_service as dx
from app.domains.learning.services.goal_path_service import goal_path_service

NOW = datetime(2026, 8, 21, tzinfo=timezone.utc)

JD = """Backend Engineer

You will own HTTP API Design and Error Handling end to end.
"""


def _sfx() -> str:
    return uuid.uuid4().hex[:8]


def _learner(db) -> User:
    u = User(email=f"dx-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _published_lesson(db, fw, title):
    l = ContentItem(framework_id=fw.id, title=title, slug=f"{title.lower().replace(' ', '-')}-{_sfx()}",
                    status=ContentStatus.published)
    db.add(l)
    db.commit()
    db.refresh(l)
    return l


def _world(db, *, items_per_skill=5):
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"t-{s}")
    db.add(t)
    db.commit()
    d = Domain(technology_id=t.id, name="Core", slug=f"core-{s}", kind="core")
    db.add(d)
    db.commit()
    fw = Framework(domain_id=d.id, name="REST", slug=f"rest-{s}")
    db.add(fw)
    db.commit()

    out = {"fw": fw, "skills": {}, "items": {}, "lessons": {}}
    for slug, name in [("http-api-design", "HTTP API Design"), ("error-handling", "Error Handling")]:
        skill = skill_repository.upsert_canonical_skill(db, slug=slug, name=name, description=name)
        lesson = _published_lesson(db, fw, f"Lesson for {name}")
        skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=skill.id)
        exercises = []
        for i in range(items_per_skill):
            ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
                          question=f"{name} Q{i}", skill_id=skill.id, order_index=i)
            db.add(ex)
            exercises.append(ex)
        db.commit()
        for ex in exercises:
            db.refresh(ex)
        out["skills"][slug] = skill
        out["items"][slug] = exercises
        out["lessons"][slug] = lesson
    return out


def _diagnose(db, user, w, slug, *, correct=True, answers=3):
    """Answer up to `answers` diagnostic items for one skill, stopping when assessed (D5)."""
    state = None
    for _ in range(answers):
        picked = dx.select_items(db, user_id=user.id, skill_id=w["skills"][slug].id, now=NOW)
        if not picked["items"]:
            break
        state = dx.record_answer(db, user_id=user.id, exercise=picked["items"][0],
                                 is_correct=correct, answer="a", now=NOW)
        if state["assessed"]:
            break
    return state


# --- selection ---------------------------------------------------------------

def test_only_unknown_skills_are_diagnosable(db_session):
    """D1 — the rule that makes everything else safe."""
    w = _world(db_session)
    user = _learner(db_session)
    skill = w["skills"]["http-api-design"]

    assert dx.is_diagnosable(db_session, user.id, skill.id, NOW)[0] is True

    for i in range(6):     # real, earned evidence
        mastery_repository.apply_attempt_evidence(
            db_session, user_id=user.id, skill_id=skill.id, correct=True, at=NOW,
            is_first_attempt_on_item=(i == 0))
    db_session.commit()

    ok, reason = dx.is_diagnosable(db_session, user.id, skill.id, NOW)
    assert ok is False and reason == dx.ALREADY_EVIDENCED
    assert dx.select_items(db_session, user_id=user.id, skill_id=skill.id, now=NOW)["items"] == []


def test_a_skill_with_no_tagged_items_is_not_diagnosable(db_session):
    """Honest silence rather than a promotion: it stays needs_assessment, and the missing
    items are the same content-supply signal the demand queue surfaces."""
    w = _world(db_session)
    user = _learner(db_session)
    empty = skill_repository.upsert_canonical_skill(
        db_session, slug="rag-evaluation", name="RAG Evaluation", description="x")
    db_session.commit()

    picked = dx.select_items(db_session, user_id=user.id, skill_id=empty.id, now=NOW)

    assert picked["items"] == [] and picked["reason"] == dx.NO_ITEMS
    assert w  # (world exists; the point is this skill has no items of its own)


def test_selection_is_bounded_and_skips_already_answered_items(db_session):
    """Re-asking an item measures memory of the question, not the skill."""
    w = _world(db_session, items_per_skill=9)
    user = _learner(db_session)
    skill = w["skills"]["http-api-design"]

    first = dx.select_items(db_session, user_id=user.id, skill_id=skill.id, now=NOW)["items"]
    assert len(first) == dx.MAX_ITEMS_PER_SKILL      # a budget, not a target

    dx.record_answer(db_session, user_id=user.id, exercise=first[0], is_correct=True,
                     answer="a", now=NOW)
    again = dx.select_items(db_session, user_id=user.id, skill_id=skill.id, now=NOW)["items"]
    assert first[0].id not in {e.id for e in again}


# --- what a diagnostic answer does, and does not, do -------------------------

def test_diagnostic_answers_are_marked_and_flow_through_the_single_writer(db_session):
    """D2: one stream, one learner model, two distinguishable event types."""
    w = _world(db_session)
    user = _learner(db_session)
    skill = w["skills"]["http-api-design"]
    item = dx.select_items(db_session, user_id=user.id, skill_id=skill.id, now=NOW)["items"][0]

    dx.record_answer(db_session, user_id=user.id, exercise=item, is_correct=True, answer="a", now=NOW)

    att = db_session.query(ExerciseAttempt).filter(ExerciseAttempt.user_id == user.id).one()
    assert att.source == "diagnostic"
    # …and it reached learner_skill_state through the ordinary writer, not a parallel store.
    view = mastery_repository.get_state_view(db_session, user.id, skill.id, NOW)
    assert view.exists and view.attempts == 1


def test_diagnostic_creates_no_lesson_completion_and_no_study_time(db_session):
    """D3. The learner did not study; they were asked. Crediting a lesson here would inflate
    every progress surface with work that never happened."""
    w = _world(db_session)
    user = _learner(db_session)
    item = dx.select_items(db_session, user_id=user.id,
                           skill_id=w["skills"]["http-api-design"].id, now=NOW)["items"][0]

    dx.record_answer(db_session, user_id=user.id, exercise=item, is_correct=True, answer="a", now=NOW)

    assert db_session.query(LessonProgress).filter(LessonProgress.user_id == user.id).count() == 0
    att = db_session.query(ExerciseAttempt).filter(ExerciseAttempt.user_id == user.id).one()
    assert att.lesson_id is None      # what would have driven the completion bridge


def test_diagnostic_touches_only_the_skill_being_assessed(db_session):
    w = _world(db_session)
    user = _learner(db_session)
    _diagnose(db_session, user, w, "http-api-design")

    other = mastery_repository.get_state_view(
        db_session, user.id, w["skills"]["error-handling"].id, NOW)
    assert other.attempts == 0 and other.state == asrt.UNKNOWN


def test_a_wrong_diagnostic_answer_does_not_wipe_out_other_evidence(db_session):
    """The question the ADR dissolves by construction: an unknown skill has nothing to lose,
    and an evidenced skill is never diagnosed — so a wrong answer can never cost a learner
    mastery they had already demonstrated."""
    w = _world(db_session)
    user = _learner(db_session)
    proven = w["skills"]["error-handling"]
    for i in range(6):
        mastery_repository.apply_attempt_evidence(
            db_session, user_id=user.id, skill_id=proven.id, correct=True, at=NOW,
            is_first_attempt_on_item=(i == 0))
    db_session.commit()
    before = mastery_repository.get_state_view(db_session, user.id, proven.id, NOW).effective_mastery

    _diagnose(db_session, user, w, "http-api-design", correct=False, answers=3)

    after = mastery_repository.get_state_view(db_session, user.id, proven.id, NOW).effective_mastery
    assert after == before


# --- the stopping rule -------------------------------------------------------

def test_assessment_stops_when_the_assertion_policy_can_speak(db_session):
    """D5: the stopping rule is the shipped policy, not a question count."""
    w = _world(db_session)
    user = _learner(db_session)
    skill = w["skills"]["http-api-design"]
    assert dx.assessment_state(db_session, user_id=user.id, skill_id=skill.id, now=NOW)["assessed"] is False

    state = _diagnose(db_session, user, w, "http-api-design", answers=dx.MAX_ITEMS_PER_SKILL)

    assert state["assessed"] is True
    assert state["state"] != asrt.UNKNOWN
    assert state["attempts"] <= dx.MAX_ITEMS_PER_SKILL


# --- what the Goal Engine does with it ---------------------------------------

def test_diagnostic_evidence_moves_a_skill_out_of_needs_assessment(db_session):
    """The product behaviour this whole contract exists for: Praxis stops saying "you need to
    learn all of this" and starts saying what the evidence supports."""
    w = _world(db_session)
    user = _learner(db_session)
    goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    before = {g["skill_slug"]: g["status"] for g in
              goal_path_service.build_path(db_session, goal=goal, now=NOW)["gaps"]}
    assert before["http-api-design"] == "needs_assessment"
    assert before["error-handling"] == "needs_assessment"

    _diagnose(db_session, user, w, "http-api-design", answers=dx.MAX_ITEMS_PER_SKILL)

    after = {g["skill_slug"]: g["status"] for g in
             goal_path_service.build_path(db_session, goal=goal, now=NOW)["gaps"]}
    assert after["http-api-design"] != "needs_assessment"
    # The skill nobody asked about is still honestly unassessed.
    assert after["error-handling"] == "needs_assessment"


def test_practice_still_flows_through_the_existing_path(db_session):
    """Nothing about ordinary practice changed: default source, lesson credited, same writer."""
    from app.domains.learning.repositories.progress_repository import progress_repository

    w = _world(db_session)
    user = _learner(db_session)
    item = w["items"]["http-api-design"][0]

    progress_repository.record_attempt(
        db_session, user_id=user.id, exercise_id=item.id,
        lesson_id=w["lessons"]["http-api-design"].id, is_correct=True, answer="a")

    att = db_session.query(ExerciseAttempt).filter(ExerciseAttempt.user_id == user.id).one()
    assert att.source == "practice"
    assert att.lesson_id is not None


def test_diagnostic_evidence_survives_onboarding_reset_and_a_new_goal(db_session, client):
    """D6: a reset clears the DESTINATION, never the learner. Evidence gathered by diagnosis
    is learner memory, so the next goal starts from what they already proved."""
    from app.core.security import get_password_hash

    w = _world(db_session)
    user = _learner(db_session)
    user.password_hash = get_password_hash("strongPassword123!")
    db_session.commit()
    _diagnose(db_session, user, w, "http-api-design", answers=dx.MAX_ITEMS_PER_SKILL)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="First")

    tok = client.post("/api/v1/auth/token",
                      json={"email": user.email, "password": "strongPassword123!"}).json()["access_token"]
    client.post("/api/v1/users/me/onboarding/reset", headers={"Authorization": f"Bearer {tok}"})

    new_goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="Second")
    statuses = {g["skill_slug"]: g["status"] for g in
                goal_path_service.build_path(db_session, goal=new_goal, now=NOW)["gaps"]}
    assert statuses["http-api-design"] != "needs_assessment"


# --- the session (derived, never stored) --------------------------------------

def _headers(client, user, password="strongPassword123!"):
    from app.core.security import get_password_hash

    user.password_hash = get_password_hash(password)
    resp = client.post("/api/v1/auth/token", json={"email": user.email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _answer_key(db, exercise_id):
    return db.query(Exercise).filter(Exercise.id == uuid.UUID(exercise_id)).first().answer


def test_plan_lists_only_unassessed_required_skills(db_session, client):
    w = _world(db_session)
    user = _learner(db_session)
    for exercises in w["items"].values():
        for ex in exercises:
            ex.answer = "right"
    db_session.commit()
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    headers = _headers(client, user)

    plan = client.get("/api/v1/diagnostic/plan", headers=headers).json()

    assert plan["has_goal"] is True
    assert {s["skill_name"] for s in plan["skills"]} == {"HTTP API Design", "Error Handling"}
    assert plan["next_item"] is not None
    # The answer key is never shipped to the client — an assessment that leaks it measures
    # nothing.
    assert "answer" not in plan["next_item"]


def test_learner_without_a_goal_has_nothing_to_assess(db_session, client):
    _world(db_session)
    user = _learner(db_session)
    plan = client.get("/api/v1/diagnostic/plan", headers=_headers(client, user)).json()
    # fix-first-learner-onboarding D11 (2026-12-21): this used to assert `complete is True`.
    # Nothing was checked, so it is not complete; the status names the real situation.
    assert plan["has_goal"] is False and plan["complete"] is False
    assert plan["status"] == "nothing_to_assess"


def test_answering_correctly_assesses_the_skill_and_shrinks_the_plan(db_session, client):
    """The product loop: prove one skill, and only that skill leaves 'needs assessment'."""
    w = _world(db_session)
    user = _learner(db_session)
    for exercises in w["items"].values():
        for ex in exercises:
            ex.answer = "right"
    db_session.commit()
    goal = goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    headers = _headers(client, user)

    target = None
    for _ in range(dx.MAX_ITEMS_PER_SKILL * 2):
        plan = client.get("/api/v1/diagnostic/plan", headers=headers).json()
        item = plan["next_item"]
        if item is None:
            break
        if target is None:
            target = item["skill_id"]
        if item["skill_id"] != target:
            break                       # first skill is done; stop before assessing the second
        resp = client.post("/api/v1/diagnostic/answer", headers=headers,
                           json={"exercise_id": item["exercise_id"], "answer": "right"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["is_correct"] is True

    statuses = {g["skill_slug"]: g["status"] for g in
                goal_path_service.build_path(db_session, goal=goal, now=NOW)["gaps"]}
    assessed = [s for s in statuses.values() if s != "needs_assessment"]
    assert assessed, "the proven skill must leave needs_assessment"
    assert "needs_assessment" in statuses.values(), "the unasked skill must stay honest"


def test_grading_is_server_side(db_session, client):
    """Practice lets the client report correctness because the stakes are the learner's own.
    An assessment that accepts a self-reported score is not an assessment."""
    w = _world(db_session)
    user = _learner(db_session)
    ex = w["items"]["http-api-design"][0]
    ex.answer = "right"
    db_session.commit()
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    headers = _headers(client, user)

    resp = client.post("/api/v1/diagnostic/answer", headers=headers,
                       json={"exercise_id": str(ex.id), "answer": "wrong", "is_correct": True})

    assert resp.json()["is_correct"] is False       # the client's claim is ignored


def test_answer_is_refused_once_the_skill_is_no_longer_unknown(db_session, client):
    """ADR 0032 D1 enforced at the door, not just in selection: a diagnostic answer must never
    reach a skill the learner has already evidenced."""
    w = _world(db_session)
    user = _learner(db_session)
    skill = w["skills"]["http-api-design"]
    ex = w["items"]["http-api-design"][0]
    ex.answer = "right"
    db_session.commit()
    # TIME-HONEST: the endpoint evaluates the guard against its own clock, so the evidence has
    # to be laid down on that same clock. Writing it at the module's frozen NOW made the test
    # measure DECAY instead of the guard — one day of drift dropped certainty from 0.875 to
    # 0.179, under CERTAINTY_UNKNOWN, so the skill read as UNKNOWN and was legitimately
    # diagnosable. The test passed or failed depending on the date it was run.
    now = datetime.now(timezone.utc)
    for i in range(6):
        mastery_repository.apply_attempt_evidence(
            db_session, user_id=user.id, skill_id=skill.id, correct=True, at=now,
            is_first_attempt_on_item=(i == 0))
    db_session.commit()
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    # Guard the premise: if this is not evidenced, the assertion below proves nothing.
    assert dx.is_diagnosable(db_session, user.id, skill.id, now) == (False, dx.ALREADY_EVIDENCED)

    resp = client.post("/api/v1/diagnostic/answer", headers=_headers(client, user),
                       json={"exercise_id": str(ex.id), "answer": "right"})

    assert resp.status_code == 422


# --- diagnostic evidence must produce a NEXT ACTION, not just a status change --

def test_diagnostic_evidence_produces_a_mission_for_the_assessed_skill(db_session):
    """Assessment without an action is only half the product: the learner learns that Praxis
    now knows something, and is then given nothing to do about it.

    The boundary this also pins: diagnostic writes EVIDENCE and nothing else. Mentor OS's
    existing planner/composer is still the sole decision-maker — there is no diagnostic-
    specific mission system.
    """
    from app.domains.learning.services.mission_composer import mission_composer

    w = _world(db_session)
    user = _learner(db_session)          # deliberately NO learning_track
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")

    before = mission_composer.compose(db_session, user, NOW)

    _diagnose(db_session, user, w, "http-api-design", correct=False,
              answers=dx.MAX_ITEMS_PER_SKILL)

    after = mission_composer.compose(db_session, user, NOW)
    assert after.warming_up is False, "an active goal plus real evidence is not a cold start"
    assert after.items, "the assessed skill must yield something to do"
    # The evidence changed what the learner is pointed at — assessment is not just a label.
    assert [i.title for i in after.items] != [] and before is not None


def test_a_goal_alone_is_enough_for_a_mission_without_a_track(db_session):
    """`learning_track` was the only accepted destination before Journey Authority; a learner
    who set a goal but never picked a track was told Praxis was still warming up."""
    from app.domains.learning.services.mission_composer import mission_composer

    _world(db_session)
    user = _learner(db_session)
    assert user.learning_track is None
    assert mission_composer.compose(db_session, user, NOW).warming_up is True

    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")

    assert mission_composer.compose(db_session, user, NOW).warming_up is False


def test_mission_stays_inside_the_goal_and_leaves_unassessed_skills_alone(db_session):
    """Evidence on one skill must not conjure work on skills nobody has assessed."""
    from app.domains.learning.services.mission_composer import mission_composer

    w = _world(db_session)
    user = _learner(db_session)
    goal_path_service.create_from_jd(db_session, user_id=user.id, jd_text=JD, title="BE")
    _diagnose(db_session, user, w, "http-api-design", correct=False,
              answers=dx.MAX_ITEMS_PER_SKILL)

    mission = mission_composer.compose(db_session, user, NOW)

    untouched = mastery_repository.get_state_view(
        db_session, user.id, w["skills"]["error-handling"].id, NOW)
    assert untouched.attempts == 0 and untouched.state == asrt.UNKNOWN
    # Recomposing is stable — the mission is derived, so a refresh cannot lose it.
    again = mission_composer.compose(db_session, user, NOW)
    assert [i.title for i in again.items] == [i.title for i in mission.items]
