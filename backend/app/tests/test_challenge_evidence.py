# Praxis924 — challenge → learner-model evidence wire (OpenSpec add-challenge-skill-evidence).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""First direct test coverage the challenge subsystem has ever had. Guards the evidence
wire end to end:

  * D2 skill resolution — modal assessed exercise skill, deterministic ties, NULL-tolerant.
  * D3 regeneration re-derives the same attribution (no per-challenge identity needed).
  * D4 emission — only a passing Submit emits, via CHALLENGE_PARAMS, best-effort isolated.
  * D5 non_mcq_attempts unlocks the Mastery rung (INV-17) and clears `provisional`.
  * D6 mentor recommendation never surfaces a draft-lesson or ungenerated challenge.
"""
import inspect
import uuid
from datetime import datetime, timezone

import pytest

from app.domains.learning.models.challenge import ChallengeAttempt, LessonChallenge
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, Technology
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.challenge_repository import challenge_repository as challenges
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import challenge_service
from app.domains.learning.services import mastery_service as ms
from app.domains.mentor.services.mentor_delivery import PresenceItem, mentor_delivery


def _sfx():
    return uuid.uuid4().hex[:8]


def _framework(db):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"Web-{s}", slug=f"web-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"FastAPI-{s}", slug=f"fastapi-{s}")
    db.add(fw); db.commit(); db.refresh(fw)
    return fw


def _lesson(db, fw, status=ContentStatus.published):
    lesson = ContentItem(framework_id=fw.id, title=f"L-{_sfx()}", slug=f"l-{_sfx()}", status=status)
    db.add(lesson); db.commit(); db.refresh(lesson)
    return lesson


def _exercise(db, lesson, skill_id, order_index=0):
    ex = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?",
        skill_id=skill_id, order_index=order_index,
    )
    db.add(ex); db.commit(); db.refresh(ex)
    return ex


def _challenge(db, lesson, skill_id=None, is_generated=True, order_index=0, title=None):
    row = LessonChallenge(
        lesson_id=lesson.id, order_index=order_index, title=title or f"C-{_sfx()}",
        skill_id=skill_id, is_generated=is_generated, description="Do the thing.",
    )
    db.add(row); db.commit(); db.refresh(row)
    return row


def _learner(db):
    u = User(email=f"l-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _skill(db, fw, name):
    return skills.create_skill_node(db, framework_id=fw.id, name=name, slug=f"{name.lower()}-{_sfx()}")


def _grade(db, monkeypatch, *, user, item, challenge_id, passed, is_submit=True):
    """Drive challenge_service.grade_attempt with the LLM judge stubbed out."""
    monkeypatch.setattr(
        challenge_service.llm_service, "grade_code",
        lambda **kw: {"passed": passed, "feedback": "stub", "scores": {"correctness": 90, "complexity": 80, "style": 85}},
    )
    return challenge_service.grade_attempt(
        db, user=user, item=item, challenge_id=challenge_id, code="print('x')", is_submit=is_submit,
    )


def _state(db, user, skill):
    return (
        db.query(LearnerSkillState)
        .filter(LearnerSkillState.user_id == user.id, LearnerSkillState.skill_id == skill.id)
        .first()
    )


T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


# --- §2 D2 skill resolution ---------------------------------------------------

def test_resolver_single_skill(db_session):
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    sk = _skill(db_session, fw, "Routing")
    for i in range(3):
        _exercise(db_session, lesson, sk.id, order_index=i)
    assert challenges.resolve_lesson_skill(db_session, lesson.id) == sk.id


def test_resolver_modal_skill_wins(db_session):
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    a, b = _skill(db_session, fw, "ModalA"), _skill(db_session, fw, "ModalB")
    _exercise(db_session, lesson, b.id, order_index=0)
    _exercise(db_session, lesson, a.id, order_index=1)
    _exercise(db_session, lesson, a.id, order_index=2)
    assert challenges.resolve_lesson_skill(db_session, lesson.id) == a.id


def test_resolver_tie_breaks_on_lowest_order_index(db_session):
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    a, b = _skill(db_session, fw, "TieA"), _skill(db_session, fw, "TieB")
    _exercise(db_session, lesson, b.id, order_index=0)   # b appears first
    _exercise(db_session, lesson, a.id, order_index=1)
    first = challenges.resolve_lesson_skill(db_session, lesson.id)
    assert first == b.id
    # Deterministic: same answer on every call.
    assert challenges.resolve_lesson_skill(db_session, lesson.id) == first


def test_resolver_untagged_lesson_returns_none(db_session):
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    _exercise(db_session, lesson, None, order_index=0)   # untagged exercise
    assert challenges.resolve_lesson_skill(db_session, lesson.id) is None


def test_create_many_populates_skill_and_regeneration_rederives(db_session, monkeypatch):
    """§2.3 + §2.4 (D3): first-time generation and regenerate_challenges attribute
    identically, because both derive from the lesson — regeneration self-heals."""
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    sk = _skill(db_session, fw, "Persist")
    _exercise(db_session, lesson, sk.id)

    summaries = [{"title": "One", "difficulty": "Easy", "topics": [], "blurb": ""},
                 {"title": "Two", "difficulty": "Medium", "topics": [], "blurb": ""}]
    rows = challenges.create_many(db_session, lesson.id, summaries)
    assert all(r.skill_id == sk.id for r in rows)

    monkeypatch.setattr(challenge_service.llm_service, "generate_challenge_list", lambda **kw: summaries)
    new_rows = challenge_service.regenerate_challenges(db_session, lesson)
    assert all(r.skill_id == sk.id for r in new_rows)
    assert {r.id for r in new_rows}.isdisjoint({r.id for r in rows})   # genuinely new rows


# --- §3/§6 evidence emission --------------------------------------------------

def test_passing_submit_moves_state_and_increments_non_mcq(db_session, monkeypatch):
    """§6.2 + §3.4: a passing Submit on a skill-linked challenge writes learner state
    through CHALLENGE_PARAMS (a pass is not a guess) and counts as non-MCQ evidence."""
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    sk = _skill(db_session, fw, "Wire")
    row = _challenge(db_session, lesson, skill_id=sk.id)
    user = _learner(db_session)

    result = _grade(db_session, monkeypatch, user=user, item=lesson, challenge_id=row.id, passed=True)
    assert result["solved"] is True

    state = _state(db_session, user, sk)
    assert state is not None
    assert state.non_mcq_attempts == 1
    # CHALLENGE_PARAMS (p_g=0.05) actually used on this path — not the MCQ default.
    assert state.p_known == pytest.approx(ms.bkt_update(ms.P_L0, True, ms.CHALLENGE_PARAMS))
    assert state.p_known != pytest.approx(ms.bkt_update(ms.P_L0, True, ms.MCQ_PARAMS))


def test_passing_submit_on_unlinked_challenge_writes_nothing(db_session, monkeypatch):
    """§6.3: the NULL-tolerance contract (INV-F / D22) — grading works, no state written."""
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    row = _challenge(db_session, lesson, skill_id=None)
    user = _learner(db_session)

    result = _grade(db_session, monkeypatch, user=user, item=lesson, challenge_id=row.id, passed=True)
    assert result["solved"] is True
    assert db_session.query(LearnerSkillState).count() == 0


def test_failing_submit_records_attempt_but_no_evidence(db_session, monkeypatch):
    """§6.4: failures are stored history, never negative evidence in Phase A (D4)."""
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    sk = _skill(db_session, fw, "Fail")
    row = _challenge(db_session, lesson, skill_id=sk.id)
    user = _learner(db_session)

    result = _grade(db_session, monkeypatch, user=user, item=lesson, challenge_id=row.id, passed=False)
    assert result["solved"] is False
    assert db_session.query(ChallengeAttempt).filter_by(user_id=user.id, challenge_id=row.id).count() == 1
    assert _state(db_session, user, sk) is None


def test_run_applies_no_evidence(db_session, monkeypatch):
    """§6.5: only a Submit is a graded observation. A passing graded practice check
    (is_submit=False) stores history but emits no evidence and marks nothing passed."""
    fw = _framework(db_session)
    lesson = _lesson(db_session, fw)
    sk = _skill(db_session, fw, "Run")
    row = _challenge(db_session, lesson, skill_id=sk.id)
    user = _learner(db_session)

    result = _grade(db_session, monkeypatch, user=user, item=lesson, challenge_id=row.id,
                    passed=True, is_submit=False)
    assert result["solved"] is False                     # a Run never solves
    assert _state(db_session, user, sk) is None          # and never evidences


def test_sandbox_run_code_cannot_record_attempts():
    """§6.5, sandbox half: /content/run-code executes code only — it has no DB session at
    all, so it structurally cannot record an attempt. Guard that shape: if someone adds a
    `db` dependency here, attempt-recording becomes possible and needs an evidence review."""
    from app.domains.curriculum.api.content import run_code
    assert "db" not in inspect.signature(run_code).parameters


def test_evidence_failure_never_costs_the_submission(db_session, monkeypatch):
    """§6.6: the attempt is the source of truth; a mastery failure is logged and swallowed.

    Runs on a REAL (non-transaction-wrapped) session: the production contract is "the
    attempt's commit survives the evidence hook's rollback", and the conftest fixture's
    outer test transaction cannot express that — its `db.rollback()` unwinds the whole
    test's data, which is exactly the artifact this test must see through. Rows are
    committed to the shared test.db, so everything created here is cleaned up at the end.
    """
    from sqlalchemy.orm import Session as SASession

    db = SASession(bind=db_session.get_bind().engine)
    created = []
    try:
        fw = _framework(db)
        lesson = _lesson(db, fw)
        sk = _skill(db, fw, "Boom")
        row = _challenge(db, lesson, skill_id=sk.id)
        user = _learner(db)
        created = [lesson, sk, user]   # `row` is removed by the bulk challenge delete below

        def _boom(*a, **kw):
            raise RuntimeError("mastery down")
        monkeypatch.setattr(mastery, "apply_attempt_evidence", _boom)

        result = _grade(db, monkeypatch, user=user, item=lesson, challenge_id=row.id, passed=True)
        assert result["passed"] is True                  # verdict still returned
        assert db.query(ChallengeAttempt).filter_by(user_id=user.id, challenge_id=row.id).count() == 1
        assert _state_ids(db, user.id, sk.id) == []      # evidence write really failed
    finally:
        db.rollback()
        for model in (ChallengeAttempt, LessonChallenge):
            db.query(model).filter_by(lesson_id=lesson.id).delete()
        from app.domains.learning.models.progress import LessonProgress
        db.query(LessonProgress).filter_by(lesson_id=lesson.id).delete()
        domain = db.query(Domain).filter_by(id=fw.domain_id).first()
        tech = db.query(Technology).filter_by(id=domain.technology_id).first() if domain else None
        for obj in [*created, fw, domain, tech]:
            if obj is not None:
                db.delete(obj)
        db.commit()
        db.close()


def _state_ids(db, user_id, skill_id):
    return (
        db.query(LearnerSkillState.id)
        .filter(LearnerSkillState.user_id == user_id, LearnerSkillState.skill_id == skill_id)
        .all()
    )


# --- §4 assertion wiring (INV-17) ---------------------------------------------

def _strong_mcq_state(db, user, skill):
    """Three first-try-correct MCQ observations on distinct items at T0 → STRONG state,
    thresholds satisfied (attempts≥3, distinct≥2, certainty=0.65, retrievability=1.0)."""
    for _ in range(3):
        mastery.apply_attempt_evidence(
            db, user_id=user.id, skill_id=skill.id, correct=True, at=T0,
            is_first_attempt_on_item=True,
        )


def test_mcq_only_evidence_caps_below_mastery(db_session):
    """§4.2: MCQ-only evidence never reaches the Mastery rung and stays provisional."""
    fw = _framework(db_session)
    user, sk = _learner(db_session), _skill(db_session, fw, "CapA")
    _strong_mcq_state(db_session, user, sk)

    view = mastery.get_state_view(db_session, user.id, sk.id, T0)
    assert view.state == "strong"
    assert view.rung == "firm"          # capped below Mastery (INV-17)
    assert view.provisional is True


def test_challenge_evidence_lifts_the_cap(db_session):
    """§4.3: with non-MCQ evidence plus satisfied thresholds, Mastery is reachable and
    the assertion is no longer provisional."""
    fw = _framework(db_session)
    user, sk = _learner(db_session), _skill(db_session, fw, "LiftA")
    _strong_mcq_state(db_session, user, sk)
    mastery.apply_attempt_evidence(
        db_session, user_id=user.id, skill_id=sk.id, correct=True, at=T0,
        is_challenge=True, is_first_attempt_on_item=True,
    )

    view = mastery.get_state_view(db_session, user.id, sk.id, T0)
    assert view.state == "strong"
    assert view.rung == "mastery"
    assert view.provisional is False


# --- §5 mentor recommendation (D6) --------------------------------------------

def test_focus_attaches_only_published_generated_challenges(db_session):
    """§5.3: a draft-lesson challenge and an ungenerated challenge are both excluded,
    and the focus item still carries its lesson link (degrade, never dead-link)."""
    fw = _framework(db_session)
    sk = _skill(db_session, fw, "Focus")

    published = _lesson(db_session, fw, status=ContentStatus.published)
    skills.tag_lesson_skill(db_session, content_item_id=published.id, skill_id=sk.id)

    draft = _lesson(db_session, fw, status=ContentStatus.draft)
    _challenge(db_session, draft, skill_id=sk.id, is_generated=True)          # draft lesson → excluded
    _challenge(db_session, published, skill_id=sk.id, is_generated=False)     # ungenerated → excluded

    focus = [PresenceItem(skill_id=str(sk.id), skill_name="Focus", kind="weak", reason="r", est_minutes=10)]
    mentor_delivery._attach_lessons(db_session, focus)
    mentor_delivery._attach_challenges(db_session, focus)
    assert focus[0].lesson_id == str(published.id)   # lesson link intact
    assert focus[0].challenge_id == ""               # nothing eligible surfaced


def test_focus_attaches_eligible_challenge(db_session):
    fw = _framework(db_session)
    sk = _skill(db_session, fw, "Eligible")
    published = _lesson(db_session, fw, status=ContentStatus.published)
    skills.tag_lesson_skill(db_session, content_item_id=published.id, skill_id=sk.id)
    row = _challenge(db_session, published, skill_id=sk.id, is_generated=True)

    focus = [PresenceItem(skill_id=str(sk.id), skill_name="Eligible", kind="weak", reason="r", est_minutes=10)]
    mentor_delivery._attach_lessons(db_session, focus)
    mentor_delivery._attach_challenges(db_session, focus)
    assert focus[0].challenge_id == str(row.id)
    assert focus[0].challenge_lesson_id == str(published.id)
    assert focus[0].lesson_id == str(published.id)
