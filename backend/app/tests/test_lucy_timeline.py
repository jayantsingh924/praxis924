# Praxis924 — Mentor timeline + continuous-presence tests (Lucy Everywhere S4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""S4 guards: the timeline is composed ONLY from recorded facts (merge order, first-pass
challenge dedup, excluded event types, deleted-referent degradation, cap, empty honesty);
presence gains the additive `progressed` flag and surface-shaped seeds; everything stays
read-only; the new payloads are contract-frozen."""
import uuid

from datetime import datetime, timedelta, timezone

from app.domains.learning.models.challenge import LessonChallenge, ChallengeAttempt
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, Technology
from app.domains.mentor.models.learner_event import LearnerEvent
from app.domains.learning.models.learner_readiness import LearnerReadiness
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import ExperienceLevel, User
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.services import mastery_service as ms
from app.domains.mentor.services import mentor_events as me
from app.domains.mentor.services.mentor_delivery import mentor_delivery, DASHBOARD, LEARN, PRACTICE, TIMELINE_CAP

NOW = datetime(2026, 7, 28, 12, 0, tzinfo=timezone.utc)


def _sfx():
    return uuid.uuid4().hex[:8]


def _learner(db):
    u = User(email=f"tl-{_sfx()}@ex.com", password_hash="x", full_name="TL",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _stack(db):
    s = _sfx()
    t = Technology(name=f"T-{s}", slug=f"t-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"D-{s}", slug=f"d-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"F-{s}", slug=f"f-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    lesson = ContentItem(framework_id=fw.id, title=f"Lesson-{s}", slug=f"l-{s}", status=ContentStatus.published)
    db.add(lesson); db.commit(); db.refresh(lesson)
    return t, lesson


def test_timeline_merges_recorded_facts_newest_first(db_session):
    db = db_session
    user = _learner(db)
    tech, lesson = _stack(db)

    me.mentor_events.emit(db, user_id=user.id, event_type=me.LESSON_COMPLETED,
                          lesson_id=lesson.id, payload={})
    ch = LessonChallenge(lesson_id=lesson.id, order_index=0, title="Solve Me", is_generated=True)
    db.add(ch); db.commit(); db.refresh(ch)
    db.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x",
                            is_submit=True, passed=True, created_at=NOW - timedelta(hours=2)))
    db.add(LearnerReadiness(user_id=user.id, technology_id=tech.id, value=0.5, skill_count=3,
                            fingerprint="f", updated_at=NOW - timedelta(hours=1)))
    db.commit()

    entries = mentor_delivery.get_timeline(db, user.id, NOW)
    kinds = [e.kind for e in entries]
    assert "lesson_completed" in kinds and "challenge_solved" in kinds and "readiness_updated" in kinds
    times = [e.occurred_at for e in entries]
    assert times == sorted(times, reverse=True)   # newest first
    solved = next(e for e in entries if e.kind == "challenge_solved")
    assert "Solve Me" in solved.title_seed
    assert any(t and "readiness" in e.title_seed for e, t in zip(entries, [1] * len(entries))
               if e.kind == "readiness_updated")


def test_timeline_dedupes_challenge_resolves(db_session):
    db = db_session
    user = _learner(db)
    _tech, lesson = _stack(db)
    ch = LessonChallenge(lesson_id=lesson.id, order_index=0, title="Twice", is_generated=True)
    db.add(ch); db.commit(); db.refresh(ch)
    for delta in (5, 1):   # solved, then re-solved later
        db.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x",
                                is_submit=True, passed=True, created_at=NOW - timedelta(hours=delta)))
    db.commit()
    entries = [e for e in mentor_delivery.get_timeline(db, user.id, NOW) if e.kind == "challenge_solved"]
    assert len(entries) == 1
    # SQLite returns the aggregated min() naive; normalize before comparing (prod is tz-aware).
    got = entries[0].occurred_at
    if got.tzinfo is None:
        got = got.replace(tzinfo=timezone.utc)
    assert got == NOW - timedelta(hours=5)   # the FIRST pass is the milestone


def test_timeline_excludes_plan_generation_and_runs(db_session):
    db = db_session
    user = _learner(db)
    _tech, lesson = _stack(db)
    me.mentor_events.emit(db, user_id=user.id, event_type=me.DAILY_PLAN_GENERATED, payload={})
    ch = LessonChallenge(lesson_id=lesson.id, order_index=0, title="RunOnly", is_generated=True)
    db.add(ch); db.commit(); db.refresh(ch)
    # A passing RUN is a practice check, not a solve; a failing SUBMIT is not a solve.
    db.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x",
                            is_submit=False, passed=True, created_at=NOW))
    db.add(ChallengeAttempt(user_id=user.id, challenge_id=ch.id, lesson_id=lesson.id, code="x",
                            is_submit=True, passed=False, created_at=NOW))
    db.commit()
    assert mentor_delivery.get_timeline(db, user.id, NOW) == []


def test_timeline_degrades_deleted_referents(db_session):
    db = db_session
    user = _learner(db)
    # Events pointing at referents that no longer exist — history must not break.
    me.mentor_events.emit(db, user_id=user.id, event_type=me.LESSON_COMPLETED,
                          lesson_id=uuid.uuid4(), payload={})
    me.mentor_events.emit(db, user_id=user.id, event_type=me.MASTERY_MILESTONE,
                          skill_id=uuid.uuid4(), payload={})
    entries = mentor_delivery.get_timeline(db, user.id, NOW)
    seeds = {e.kind: e.title_seed for e in entries}
    assert seeds["lesson_completed"] == "Completed a lesson"
    assert seeds["mastery_milestone"] == "Reached a mastery milestone"


def test_timeline_is_capped_and_empty_for_fresh_learner(db_session):
    db = db_session
    fresh = _learner(db)
    assert mentor_delivery.get_timeline(db, fresh.id, NOW) == []

    busy = _learner(db)
    for i in range(TIMELINE_CAP + 10):
        db.add(LearnerEvent(user_id=busy.id, event_type=me.LESSON_COMPLETED, mode="contextual",
                            occurred_at=NOW - timedelta(minutes=i)))
    db.commit()
    assert len(mentor_delivery.get_timeline(db, busy.id, NOW)) == TIMELINE_CAP


def _weak(db, user, skill):
    db.add(LearnerSkillState(
        user_id=user.id, skill_id=skill.id, p_known=0.3, half_life_days=10.0, last_practiced_at=NOW,
        attempts=4, first_try_correct=1, distinct_items=2,
        engine_version=ms.ENGINE_VERSION, rule_version="mastery-policy-v1",
    )); db.commit()


def test_presence_surface_seeds_and_progressed(db_session):
    db = db_session
    user = _learner(db)
    tech, lesson = _stack(db)
    fw_id = lesson.framework_id
    sk = skills.create_skill_node(db, framework_id=fw_id, name="Hooks", slug=f"hooks-{_sfx()}")
    _weak(db, user, sk)

    learn = mentor_delivery.get_presence(db, user.id, LEARN, NOW)
    practice = mentor_delivery.get_presence(db, user.id, PRACTICE, NOW)
    dash = mentor_delivery.get_presence(db, user.id, DASHBOARD, NOW)
    assert "Hooks" in learn.greeting_seed and "pick it up" in learn.greeting_seed
    assert "Hooks" in practice.greeting_seed and "Evidence time" in practice.greeting_seed
    assert dash.greeting_seed == "Here's what will help you most today."
    # Same plan on every surface — only the frame changes.
    assert [i.skill_id for i in learn.today_focus] == [i.skill_id for i in practice.today_focus]
    # A weak skill has not progressed; the flag is present and False.
    assert learn.today_focus[0].progressed is False


def test_presence_warming_up_stays_honest_per_surface(db_session):
    db = db_session
    user = _learner(db)
    for surface in (LEARN, PRACTICE):
        p = mentor_delivery.get_presence(db, user.id, surface, NOW)
        assert p.warming_up is True
        assert "{skill}" not in p.greeting_seed   # never a leaked template or fake skill


def test_timeline_writes_nothing(db_session):
    db = db_session
    user = _learner(db)
    _tech, lesson = _stack(db)
    me.mentor_events.emit(db, user_id=user.id, event_type=me.LESSON_COMPLETED,
                          lesson_id=lesson.id, payload={})
    before = (db.query(LearnerEvent).count(), db.query(ChallengeAttempt).count(),
              db.query(LearnerReadiness).count())
    mentor_delivery.get_timeline(db, user.id, NOW)
    after = (db.query(LearnerEvent).count(), db.query(ChallengeAttempt).count(),
             db.query(LearnerReadiness).count())
    assert after == before


def test_response_schema_freeze():
    from app.domains.mentor.api.mentor import MentorTimelineOut, TimelineEntryOut, PresenceItemOut
    assert set(MentorTimelineOut.model_fields) == {"policy_version", "generated_at", "entries"}
    # `technology_slug`/`technology_name` are the audit-S5 additive extension (owner
    # ruling 2026-08-04): entries carry their home technology so the client can LABEL
    # other-track history instead of letting it read as current guidance.
    assert set(TimelineEntryOut.model_fields) == {
        "kind", "occurred_at", "title_seed", "skill_id", "lesson_id",
        "technology_slug", "technology_name",
    }
    # S2 froze this additive-only; S4's `progressed` is the additive extension.
    assert set(PresenceItemOut.model_fields) == {
        "skill_id", "skill_name", "kind", "reason", "est_minutes",
        "lesson_id", "lesson_title", "challenge_id", "challenge_title", "challenge_lesson_id",
        "progressed",
    }
