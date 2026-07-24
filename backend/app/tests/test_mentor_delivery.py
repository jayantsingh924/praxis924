# Praxis924 — Lucy ambient presence tests (ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""Presence is the default mode: honest warming-up when dormant (cold-start, D8), real
focus from the Mentor OS plan otherwise. Lucy assembles, never computes."""
import uuid
from datetime import datetime, timezone

from app.models.content import Technology, Domain, Framework
from app.models.learner_state import LearnerSkillState
from app.models.user import User, ExperienceLevel
from app.repositories.skill_repository import skill_repository as skills
from app.services.mentor_delivery import mentor_delivery, DASHBOARD
from app.services import mastery_service as ms

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _learner(db):
    u = User(email=f"l-{_sfx()}@ex.com", password_hash="x", full_name="L",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _framework(db):
    s = _sfx()
    t = Technology(name=f"JS-{s}", slug=f"js-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"R-{s}", slug=f"r-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    return fw


def _weak(db, user, skill):
    s = LearnerSkillState(
        user_id=user.id, skill_id=skill.id, p_known=0.3, half_life_days=10.0, last_practiced_at=NOW,
        attempts=4, first_try_correct=1, distinct_items=2,
        engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    )
    db.add(s); db.commit(); db.refresh(s)


def test_presence_is_warming_up_when_dormant(db_session):
    user = _learner(db_session)
    p = mentor_delivery.get_presence(db_session, user.id, DASHBOARD, NOW)
    assert p.warming_up is True
    assert p.today_focus == []
    assert p.est_minutes == 0
    assert p.greeting_seed                      # still present — Lucy is there, honestly


def test_presence_reflects_the_plan(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    _weak(db_session, user, skills.create_skill_node(db_session, framework_id=fw.id, name="Closures", slug="closures"))
    p = mentor_delivery.get_presence(db_session, user.id, DASHBOARD, NOW)
    assert p.warming_up is False
    assert len(p.today_focus) >= 1
    assert p.est_minutes > 0
    assert p.today_focus[0].reason              # engine-derived reason carried verbatim (D34)
    assert p.surface == DASHBOARD
