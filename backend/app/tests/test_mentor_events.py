# Praxis924 — Mentor OS Observe log tests (ADR 0020).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Guards the append-only Observe log: emit/read, the single-appender invariant (L10-ish —
only mentor_events constructs LearnerEvent), and that the planner emits daily_plan_generated
for a real plan but stays silent (dormant) for an empty one."""
import pathlib
import re
import uuid
from datetime import datetime, timezone

from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.mentor.models.learner_event import LearnerEvent
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery
from app.domains.learning.repositories.progress_repository import progress_repository as progress
from app.domains.mentor.services import mentor_events as me
from app.domains.learning.services import planner_service as pl
from app.domains.learning.services import mastery_service as ms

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


def test_emit_appends_and_reads_back(db_session):
    user = _learner(db_session)
    ev = me.mentor_events.emit(db_session, user_id=user.id, event_type=me.MASTERY_MILESTONE,
                               mode=me.AMBIENT, payload={"skill": "loops"})
    assert ev.id is not None and ev.mode == "ambient"
    got = me.mentor_events.recent(db_session, user.id, event_type=me.MASTERY_MILESTONE)
    assert len(got) == 1 and got[0].payload["skill"] == "loops"


def test_only_mentor_events_appends_the_log():
    app_root = pathlib.Path(__file__).resolve().parents[1]   # backend/app
    pat = re.compile(r"LearnerEvent\(")
    allowed = {"mentor_events.py", "learner_event.py"}
    offenders = []
    for py in app_root.rglob("*.py"):
        if py.name in allowed or "tests" in py.parts:
            continue
        for i, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            if pat.search(line):
                offenders.append(f"{py.relative_to(app_root)}:{i}")
    assert not offenders, f"LearnerEvent constructed outside mentor_events.emit: {offenders}"


def test_planner_emits_daily_plan_generated_for_real_plan(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    _weak(db_session, user, skills.create_skill_node(db_session, framework_id=fw.id, name="Closures", slug="closures"))
    plan = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert plan.items                                        # non-empty
    events = me.mentor_events.recent(db_session, user.id, event_type=me.DAILY_PLAN_GENERATED)
    assert len(events) == 1
    assert events[0].mode == "ambient"                       # presence, not a push
    assert events[0].payload["plan_id"] == str(plan.id)


def test_planner_silent_when_plan_empty(db_session):
    user = _learner(db_session)
    plan = pl.planner_service.get_or_build_plan(db_session, user.id, NOW)
    assert plan.items == []
    assert me.mentor_events.recent(db_session, user.id) == []   # dormant — no event


def test_mastery_milestone_emitted_on_crossing(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    sk = skills.create_skill_node(db_session, framework_id=fw.id, name="DI", slug="di")
    # A passed coding challenge jumps p_known 0.25 -> ~0.88, crossing the 0.8 milestone.
    mastery.apply_attempt_evidence(db_session, user_id=user.id, skill_id=sk.id, correct=True, at=NOW, is_challenge=True)
    events = me.mentor_events.recent(db_session, user.id, event_type=me.MASTERY_MILESTONE)
    assert len(events) == 1 and events[0].mode == "contextual"


def test_lesson_completed_emitted(db_session):
    fw = _framework(db_session); user = _learner(db_session)
    lesson = ContentItem(framework_id=fw.id, title="L", slug=f"l-{_sfx()}")
    db_session.add(lesson); db_session.commit(); db_session.refresh(lesson)
    progress.set_lesson_complete(db_session, user.id, lesson.id, completed=True)
    events = me.mentor_events.recent(db_session, user.id, event_type=me.LESSON_COMPLETED)
    assert len(events) == 1 and events[0].mode == "contextual"
