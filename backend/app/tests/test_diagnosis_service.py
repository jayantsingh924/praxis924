# Praxis924 — Mentor OS Diagnosis Engine tests (Spec 4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards the prerequisite-first ⭐ moat behaviour (deepest unmet node) and each
own-evidence diagnosis. Deterministic, read-only."""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import Technology, Domain, Framework
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import diagnosis_service as dx
from app.domains.learning.services import mastery_service as ms

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _framework(db):
    s = _sfx()
    t = Technology(name=f"JS-{s}", slug=f"js-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"R-{s}", slug=f"r-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    return fw


def _learner(db):
    u = User(email=f"l-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _node(db, fw, slug):
    return skills.create_skill_node(db, framework_id=fw.id, name=slug.title(), slug=slug)


def _state(db, user, skill, *, p_known, attempts, first_try_correct, distinct_items, half_life=10.0):
    s = LearnerSkillState(
        user_id=user.id, skill_id=skill.id, p_known=p_known, half_life_days=half_life,
        last_practiced_at=NOW, attempts=attempts, first_try_correct=first_try_correct,
        distinct_items=distinct_items, engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    )
    db.add(s); db.commit(); db.refresh(s)
    return s


def _strong(db, user, skill):
    return _state(db, user, skill, p_known=0.9, attempts=8, first_try_correct=7, distinct_items=3)


# --- prerequisite-first (the moat) ------------------------------------------

def test_weak_prerequisite_points_at_unmet_base(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    a, b = _node(db_session, fw, "async"), _node(db_session, fw, "functions")
    skills.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=b.id)  # async requires functions
    _strong(db_session, user, a)          # A itself looks fine …
    # B has no state → unknown → unmet.
    d = dx.diagnosis_service.diagnose(db_session, user.id, a.id, NOW)
    assert d.primary_type == dx.WEAK_PREREQUISITE
    assert d.prerequisite_target == b.id


def test_weak_prerequisite_finds_deepest(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    a, b, c = _node(db_session, fw, "a"), _node(db_session, fw, "b"), _node(db_session, fw, "c")
    skills.add_prerequisite(db_session, skill_id=a.id, prerequisite_id=b.id)   # A requires B
    skills.add_prerequisite(db_session, skill_id=b.id, prerequisite_id=c.id)   # B requires C
    _strong(db_session, user, a)
    _strong(db_session, user, b)          # B is met …
    _state(db_session, user, c, p_known=0.3, attempts=4, first_try_correct=1, distinct_items=2)  # … but C (deepest) is weak
    d = dx.diagnosis_service.diagnose(db_session, user.id, a.id, NOW)
    assert d.primary_type == dx.WEAK_PREREQUISITE
    assert d.prerequisite_target == c.id   # the bottom of the broken chain


# --- own-evidence diagnoses (all prerequisites met / none) ------------------

def test_never_attempted(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    s = _node(db_session, fw, "loops")
    d = dx.diagnosis_service.diagnose(db_session, user.id, s.id, NOW)
    assert d.primary_type == dx.NEVER_ATTEMPTED


def test_looks_memorized(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    s = _node(db_session, fw, "oop")
    _state(db_session, user, s, p_known=0.85, attempts=8, first_try_correct=2, distinct_items=3)  # high mastery, low first-try
    d = dx.diagnosis_service.diagnose(db_session, user.id, s.id, NOW)
    assert d.primary_type == dx.LOOKS_MEMORIZED


def test_low_mastery_low_volume(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    s = _node(db_session, fw, "closures")
    _state(db_session, user, s, p_known=0.35, attempts=4, first_try_correct=2, distinct_items=2)  # low mastery
    d = dx.diagnosis_service.diagnose(db_session, user.id, s.id, NOW)
    assert d.primary_type == dx.LOW_MASTERY_LOW_VOLUME


def test_on_track_when_strong(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    s = _node(db_session, fw, "arrays")
    _strong(db_session, user, s)
    d = dx.diagnosis_service.diagnose(db_session, user.id, s.id, NOW)
    assert d.primary_type == dx.ON_TRACK


def test_diagnosis_is_deterministic(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    s = _node(db_session, fw, "promises")
    _state(db_session, user, s, p_known=0.35, attempts=4, first_try_correct=2, distinct_items=2)
    d1 = dx.diagnosis_service.diagnose(db_session, user.id, s.id, NOW)
    d2 = dx.diagnosis_service.diagnose(db_session, user.id, s.id, NOW)
    assert d1.primary_type == d2.primary_type
