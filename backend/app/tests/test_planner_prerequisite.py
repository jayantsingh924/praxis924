# Praxis924 — Mentor OS planner: prerequisite redirect + dedupe + skill_name (Spec 5 / D13).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A WEAK_PREREQUISITE must not surface the blocked symptom skill — it redirects to the deepest
unmet prerequisite the learner should actually practice, deduped, and every item is named."""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import Technology, Domain, Framework
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import planner_service as pl
from app.domains.learning.services import mastery_service as ms

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _learner(db):
    u = User(email=f"pp-{_sfx()}@ex.com", password_hash="x", full_name="PP",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _canon(db, slug, name):
    return skills.upsert_canonical_skill(db, name=name, slug=f"{slug}-{_sfx()}")


def _state(db, user, skill, p_known):
    s = LearnerSkillState(
        user_id=user.id, skill_id=skill.id, p_known=p_known, half_life_days=10.0,
        last_practiced_at=NOW, attempts=4, first_try_correct=1, distinct_items=3,
        engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    )
    db.add(s); db.commit(); db.refresh(s)


def test_weak_prerequisite_redirects_and_dedupes(db_session):
    db = db_session
    user = _learner(db)
    # root ← mid ← top ; root is weak, so mid and top are both blocked and redirect to root.
    root = _canon(db, "root", "Root Skill")
    mid = _canon(db, "mid", "Mid Skill")
    top = _canon(db, "top", "Top Skill")
    skills.add_prerequisite(db, skill_id=mid.id, prerequisite_id=root.id)
    skills.add_prerequisite(db, skill_id=top.id, prerequisite_id=mid.id)
    _state(db, user, root, 0.2)   # weak root
    _state(db, user, mid, 0.2)    # weak too, but its deepest unmet prereq is root
    _state(db, user, top, 0.2)

    plan = pl.planner_service.get_or_build_plan(db, user.id, NOW)
    skill_ids = [it["skill_id"] for it in plan.items]
    # The blocked skills collapse onto the one root to fix — root appears once, top never as a symptom.
    assert str(root.id) in skill_ids
    assert str(top.id) not in skill_ids
    assert len(skill_ids) == len(set(skill_ids))          # deduped
    for it in plan.items:                                  # every item is named
        assert it["skill_name"]
