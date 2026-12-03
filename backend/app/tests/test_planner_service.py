# Praxis924 — Mentor OS Action Planner tests (Spec 5).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards deterministic + stable planning (INV-30/INV-36), the budget bound (D15), the
momentum guard (D24/D25), and per-item recommendation_id + prediction (D35/D17)."""
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import Technology, Domain, Framework
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import planner_service as pl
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


def _weak_state(db, user, skill):
    s = LearnerSkillState(
        user_id=user.id, skill_id=skill.id, p_known=0.3, half_life_days=10.0,
        last_practiced_at=NOW, attempts=4, first_try_correct=1, distinct_items=2,
        engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    )
    db.add(s); db.commit(); db.refresh(s)
    return s


def test_empty_plan_when_no_state(db_session):
    user = _learner(db_session)
    plan = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert plan.items == []
    assert plan.est_minutes == 0


def test_plan_item_carries_recommendation_id_and_prediction(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    w = _node(db_session, fw, "closures")
    _weak_state(db_session, user, w)
    plan = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert len(plan.items) >= 1
    item = next(i for i in plan.items if i["skill_id"] == str(w.id))
    assert item["kind"] == "practice"
    assert item["diagnosis"] == dx.LOW_MASTERY_LOW_VOLUME
    assert item["recommendation_id"]                 # D35
    assert "prediction" in item                      # D17
    # internal sort fields are stripped from the persisted item
    assert "bucket" not in item and "skill_slug" not in item


def test_plan_stable_within_day(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    _weak_state(db_session, user, _node(db_session, fw, "x"))
    p1 = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    p2 = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert p1.id == p2.id
    assert p1.items == p2.items                      # cached — same recommendation_ids (INV-36)


def test_plan_bounded_by_budget(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    for i in range(10):
        _weak_state(db_session, user, _node(db_session, fw, f"s{i:02d}"))
    plan = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert 0 < plan.est_minutes <= pl.BUDGET_MINUTES  # smallest effective, not "do everything"


def test_momentum_keeps_a_frontier_win_despite_many_weak(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    for i in range(5):
        _weak_state(db_session, user, _node(db_session, fw, f"weak{i}"))
    _node(db_session, fw, "zz_frontier")             # never-attempted, no prereqs -> frontier
    plan = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    diags = [i["diagnosis"] for i in plan.items]
    # Without the momentum guard the budget would be all remediation; the guard keeps a win.
    assert dx.NEVER_ATTEMPTED in diags
    assert dx.LOW_MASTERY_LOW_VOLUME in diags
