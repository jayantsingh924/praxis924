# Praxis924 — Mentor OS mastery backfill: replay-correctness + idempotency (INV-B).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""`rebuild_and_persist` must reproduce the incrementally-written row from the same attempt
stream (INV-B) and be idempotent — the two guarantees the production backfill relies on."""
import uuid

from app.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType, LessonLevel
from app.models.learner_state import LearnerSkillState
from app.models.user import User, ExperienceLevel
from app.repositories.skill_repository import skill_repository as skills
from app.repositories.progress_repository import progress_repository as progress
from app.repositories.mastery_repository import mastery_repository as mastery


def _sfx():
    return uuid.uuid4().hex[:8]


def _fixture(db):
    s = _sfx()
    t = Technology(name=f"Py-{s}", slug=f"py-{s}"); db.add(t); db.commit(); db.refresh(t)
    d = Domain(technology_id=t.id, name=f"W-{s}", slug=f"w-{s}", kind="specialization")
    db.add(d); db.commit(); db.refresh(d)
    fw = Framework(domain_id=d.id, name=f"R-{s}", slug=f"r-{s}"); db.add(fw); db.commit(); db.refresh(fw)
    lesson = ContentItem(framework_id=fw.id, title="L", slug=f"l-{s}", level=LessonLevel.basic)
    db.add(lesson); db.commit(); db.refresh(lesson)
    skill = skills.create_skill_node(db, framework_id=None, name="Input Modeling", slug=f"input-{s}")
    exs = []
    for i in range(3):
        e = Exercise(lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
                     slot_key=f"mcq.std.{i:02d}", question=f"q{i}", order_index=i, skill_id=skill.id)
        db.add(e); exs.append(e)
    db.commit()
    u = User(email=f"bf-{s}@ex.com", password_hash="x", full_name="BF",
             experience_level=ExperienceLevel.fresher, target_role="Dev")
    db.add(u); db.commit(); db.refresh(u)
    return u, lesson, skill, exs


def _snap(row):
    return (round(row.p_known, 6), round(row.half_life_days, 6), row.attempts,
            row.first_try_correct, row.distinct_items)


def test_backfill_matches_incremental_and_is_idempotent(db_session):
    db = db_session
    u, lesson, skill, exs = _fixture(db)

    # Real attempts through the live path — the hook builds state incrementally.
    progress.record_attempt(db, user_id=u.id, exercise_id=exs[0].id, lesson_id=lesson.id, is_correct=True, answer="a")
    progress.record_attempt(db, user_id=u.id, exercise_id=exs[1].id, lesson_id=lesson.id, is_correct=False, answer="a")
    progress.record_attempt(db, user_id=u.id, exercise_id=exs[2].id, lesson_id=lesson.id, is_correct=True, answer="a")

    incremental = _snap(db.query(LearnerSkillState).filter_by(user_id=u.id, skill_id=skill.id).first())

    # INV-B: replaying the immutable stream reproduces the incremental row exactly.
    n = mastery.rebuild_and_persist(db, u.id, skill.id)
    assert n == 3
    rebuilt = _snap(db.query(LearnerSkillState).filter_by(user_id=u.id, skill_id=skill.id).first())
    assert rebuilt == incremental

    # Idempotent: a second replay changes nothing.
    mastery.rebuild_and_persist(db, u.id, skill.id)
    assert _snap(db.query(LearnerSkillState).filter_by(user_id=u.id, skill_id=skill.id).first()) == rebuilt

    # Replay only: the attempt history is untouched (still 3 rows).
    from app.models.progress import ExerciseAttempt
    assert db.query(ExerciseAttempt).filter_by(user_id=u.id).count() == 3


def test_backfill_noop_when_no_tagged_attempts(db_session):
    db = db_session
    u, lesson, skill, exs = _fixture(db)
    assert mastery.rebuild_and_persist(db, u.id, skill.id) == 0
    assert db.query(LearnerSkillState).filter_by(user_id=u.id, skill_id=skill.id).first() is None
