# Praxis924 — Mentor OS mastery backfill: replay-correctness + idempotency (INV-B).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""`rebuild_and_persist` must reproduce the incrementally-written row from the same attempt
stream (INV-B) and be idempotent — the two guarantees the production backfill relies on."""
import uuid

from app.domains.curriculum.models.content import Technology, Domain, Framework, ContentItem, Exercise, ExerciseType, LessonLevel
from app.domains.learning.models.learner_state import LearnerSkillState
from app.domains.identity.models.user import User, ExperienceLevel
from app.domains.learning.repositories.skill_repository import skill_repository as skills
from app.domains.learning.repositories.progress_repository import progress_repository as progress
from app.domains.learning.repositories.mastery_repository import mastery_repository as mastery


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
            row.first_try_correct, row.distinct_items, row.non_mcq_attempts)


def _challenge(db, lesson, skill_id):
    from app.domains.learning.models.challenge import LessonChallenge
    row = LessonChallenge(lesson_id=lesson.id, order_index=0, title=f"C-{_sfx()}",
                          skill_id=skill_id, is_generated=True, description="Do it.")
    db.add(row); db.commit(); db.refresh(row)
    return row


def _grade(db, monkeypatch, *, user, lesson, challenge_id, passed, is_submit=True):
    """Drive the LIVE emission path with the judge stubbed — parity is against this."""
    from app.domains.learning.services import challenge_service
    monkeypatch.setattr(
        challenge_service.llm_service, "grade_code",
        lambda **kw: {"passed": passed, "feedback": "stub", "scores": None},
    )
    return challenge_service.grade_attempt(
        db, user=user, item=lesson, challenge_id=challenge_id, code="x", is_submit=is_submit,
    )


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
    from app.domains.learning.models.progress import ExerciseAttempt
    assert db.query(ExerciseAttempt).filter_by(user_id=u.id).count() == 3


def test_backfill_noop_when_no_tagged_attempts(db_session):
    db = db_session
    u, lesson, skill, exs = _fixture(db)
    assert mastery.rebuild_and_persist(db, u.id, skill.id) == 0
    assert db.query(LearnerSkillState).filter_by(user_id=u.id, skill_id=skill.id).first() is None


# --- fix-mixed-evidence-rebuild: challenge replay parity (INV-B restored) ----

def _row(db, u, skill):
    return db.query(LearnerSkillState).filter_by(user_id=u.id, skill_id=skill.id).first()


def test_mixed_evidence_rebuild_matches_incremental(db_session, monkeypatch):
    """§2.1 — MCQ + passing challenge Submit: rebuilt row == incremental row field for
    field, including non_mcq_attempts; idempotent on re-run."""
    db = db_session
    u, lesson, skill, exs = _fixture(db)
    ch = _challenge(db, lesson, skill.id)

    progress.record_attempt(db, user_id=u.id, exercise_id=exs[0].id, lesson_id=lesson.id, is_correct=True, answer="a")
    progress.record_attempt(db, user_id=u.id, exercise_id=exs[1].id, lesson_id=lesson.id, is_correct=False, answer="a")
    _grade(db, monkeypatch, user=u, lesson=lesson, challenge_id=ch.id, passed=True)

    incremental = _snap(_row(db, u, skill))
    assert incremental[5] == 1                       # non_mcq_attempts written live

    n = mastery.rebuild_and_persist(db, u.id, skill.id)
    assert n == 3                                    # 2 MCQ + 1 challenge observation
    rebuilt = _snap(_row(db, u, skill))
    assert rebuilt == incremental                    # INV-B holds for the mixed stream

    mastery.rebuild_and_persist(db, u.id, skill.id)  # idempotent
    assert _snap(_row(db, u, skill)) == rebuilt


def test_replay_excludes_runs_and_failing_submits(db_session, monkeypatch):
    """§2.2 — Runs and failing Submits never become observations; a fail-then-pass
    challenge keeps is_first=False parity (distinct_items matches the live path)."""
    db = db_session
    u, lesson, skill, exs = _fixture(db)
    ch = _challenge(db, lesson, skill.id)

    _grade(db, monkeypatch, user=u, lesson=lesson, challenge_id=ch.id, passed=True, is_submit=False)  # Run
    _grade(db, monkeypatch, user=u, lesson=lesson, challenge_id=ch.id, passed=False)                  # failing Submit
    _grade(db, monkeypatch, user=u, lesson=lesson, challenge_id=ch.id, passed=True)                   # the pass

    incremental = _snap(_row(db, u, skill))
    assert incremental[2] == 1                       # exactly one observation applied live
    assert incremental[4] == 0                       # pass wasn't the first Submit → no distinct_item
    assert incremental[5] == 1

    n = mastery.rebuild_and_persist(db, u.id, skill.id)
    assert n == 1                                    # replay emits only the pass
    assert _snap(_row(db, u, skill)) == incremental


def test_replay_tolerates_deleted_challenge_history(db_session, monkeypatch):
    """§2.3 — history whose challenge is gone is a documented replay shadow: the rebuild
    completes, omitting what can no longer be attributed (never an error)."""
    db = db_session
    u, lesson, skill, exs = _fixture(db)
    ch = _challenge(db, lesson, skill.id)

    progress.record_attempt(db, user_id=u.id, exercise_id=exs[0].id, lesson_id=lesson.id, is_correct=True, answer="a")
    _grade(db, monkeypatch, user=u, lesson=lesson, challenge_id=ch.id, passed=True)
    assert _snap(_row(db, u, skill))[5] == 1

    from app.domains.learning.repositories.challenge_repository import challenge_repository
    challenge_repository.delete_for_lesson(db, lesson.id)   # regeneration-style hard delete

    n = mastery.rebuild_and_persist(db, u.id, skill.id)     # must not raise
    assert n == 1                                           # only the MCQ observation remains
    rebuilt = _snap(_row(db, u, skill))
    assert rebuilt[2] == 1 and rebuilt[5] == 0              # challenge evidence unattributable now
