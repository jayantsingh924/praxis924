# Praxis924 — Mentor OS mastery repository tests (ADR 0019, the single writer).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards ADR 0019's load-bearing invariants on learner_skill_state:
  * INV-A single writer — only mastery_repository assigns .p_known (regex scan over app/).
  * INV-B rebuildable — the incrementally-written row equals an in-order replay of the stream.
  * INV-G challenge weighting persists; versions are stamped (INV-D).
"""
import pathlib
import re
import uuid
from datetime import datetime, timezone, timedelta

import pytest

from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.repositories.progress_repository import progress_repository as progress
from app.domains.learning.services import mastery_service as ms


def _sfx():
    return uuid.uuid4().hex[:8]


def _framework(db):
    s = _sfx()
    t = Technology(name=f"JS-{s}", slug=f"js-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"Web-{s}", slug=f"web-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"React-{s}", slug=f"react-{s}")
    db.add(fw); db.commit(); db.refresh(fw)
    return fw


def _learner(db):
    u = User(email=f"l-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _exercise(db, fw, skill_id):
    lesson = ContentItem(framework_id=fw.id, title=f"L-{_sfx()}", slug=f"l-{_sfx()}")
    db.add(lesson); db.commit(); db.refresh(lesson)
    ex = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq, question="Q?", skill_id=skill_id)
    db.add(ex); db.commit(); db.refresh(ex)
    return ex


T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


# --- apply ------------------------------------------------------------------

def test_first_attempt_creates_state(db_session):
    fw = _framework(db_session)
    user = _learner(db_session)
    skill = skills.create_skill_node(db_session, framework_id=fw.id, name="DI", slug="di")
    state = mastery.apply_attempt_evidence(
        db_session, user_id=user.id, skill_id=skill.id, correct=True, at=T0, is_first_attempt_on_item=True,
    )
    assert state.p_known == pytest.approx(ms.bkt_update(ms.P_L0, True, ms.MCQ_PARAMS))
    assert state.attempts == 1
    assert state.first_try_correct == 1
    assert state.distinct_items == 1
    assert state.engine_version == ms.ENGINE_VERSION
    assert state.rule_version  # stamped (INV-D)
    assert state.last_practiced_at is not None


def test_challenge_moves_more_than_mcq(db_session):
    fw = _framework(db_session)
    u1, u2 = _learner(db_session), _learner(db_session)
    skill = skills.create_skill_node(db_session, framework_id=fw.id, name="Routing", slug="routing")
    mcq = mastery.apply_attempt_evidence(db_session, user_id=u1.id, skill_id=skill.id, correct=True, at=T0)
    chal = mastery.apply_attempt_evidence(db_session, user_id=u2.id, skill_id=skill.id, correct=True, at=T0, is_challenge=True)
    assert chal.p_known > mcq.p_known   # INV-G persisted


# --- INV-B: incremental write == in-order replay ----------------------------

def test_incremental_matches_rebuild(db_session):
    fw = _framework(db_session)
    user = _learner(db_session)
    skill = skills.create_skill_node(db_session, framework_id=fw.id, name="State", slug="state")
    ex = _exercise(db_session, fw, skill.id)

    seq = [(True, T0), (False, T0 + timedelta(days=2)), (True, T0 + timedelta(days=4))]
    for i, (correct, at) in enumerate(seq):
        db_session.add(ExerciseAttempt(
            user_id=user.id, exercise_id=ex.id, lesson_id=ex.lesson_id, is_correct=correct, created_at=at,
        ))
        db_session.commit()
        mastery.apply_attempt_evidence(
            db_session, user_id=user.id, skill_id=skill.id, correct=correct, at=at,
            is_first_attempt_on_item=(i == 0),
        )

    state = (
        db_session.query(LearnerSkillState)
        .filter(LearnerSkillState.user_id == user.id, LearnerSkillState.skill_id == skill.id)
        .first()
    )
    proj = mastery.rebuild_state(db_session, user.id, skill.id)

    assert state.p_known == pytest.approx(proj.p_known)
    assert state.half_life_days == pytest.approx(proj.half_life_days)
    assert state.attempts == proj.attempts == 3
    assert state.first_try_correct == proj.first_try_correct == 1   # first attempt correct
    assert state.distinct_items == proj.distinct_items == 1         # one exercise


# --- INV-A: single writer ---------------------------------------------------

def test_only_mastery_repository_assigns_p_known():
    app_root = pathlib.Path(__file__).resolve().parents[1]   # backend/app
    assign = re.compile(r"\.p_known\s*=(?!=)")               # attribute assignment, not ==
    offenders = []
    for py in app_root.rglob("*.py"):
        if py.name == "mastery_repository.py" or "tests" in py.parts:
            continue
        for i, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            if assign.search(line):
                offenders.append(f"{py.relative_to(app_root)}:{i}")
    assert not offenders, f".p_known assigned outside mastery_repository (INV-A): {offenders}"


# --- live hook: record_attempt -> mastery -----------------------------------

def test_record_attempt_updates_mastery_when_tagged(db_session):
    fw = _framework(db_session)
    user = _learner(db_session)
    skill = skills.create_skill_node(db_session, framework_id=fw.id, name="Hooks", slug="hooks")
    ex = _exercise(db_session, fw, skill.id)
    progress.record_attempt(
        db_session, user_id=user.id, exercise_id=ex.id, lesson_id=ex.lesson_id, is_correct=True, answer="a",
    )
    state = (
        db_session.query(LearnerSkillState)
        .filter(LearnerSkillState.user_id == user.id, LearnerSkillState.skill_id == skill.id)
        .first()
    )
    assert state is not None and state.attempts == 1


def test_record_attempt_noop_when_exercise_untagged(db_session):
    fw = _framework(db_session)
    user = _learner(db_session)
    ex = _exercise(db_session, fw, None)   # skill_id NULL — untagged
    progress.record_attempt(
        db_session, user_id=user.id, exercise_id=ex.id, lesson_id=ex.lesson_id, is_correct=True, answer="a",
    )
    assert db_session.query(LearnerSkillState).count() == 0   # nothing guessed onto a node (D22/INV-F)
