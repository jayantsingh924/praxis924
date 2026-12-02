# Praxis924 — learner attempt history must survive exercise regeneration/deletion.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Regression cover for the P0 data-loss bug: the generation workflow DELETEs a
# lesson's Exercise rows and re-inserts them, and `exercise_attempts.exercise_id`
# used to CASCADE — so regenerating a lesson silently wiped every learner's
# attempt history for it.
#
# NOTE ON THE ENGINE: the shared `db_session` fixture runs inside an open
# transaction, and SQLite ignores `PRAGMA foreign_keys` once a transaction is
# underway — a delete test written against that fixture would pass without ever
# enforcing the constraint. These tests therefore build their own engine with FK
# enforcement switched on at connect time. Postgres is the real target; this is a
# proxy that fails loudly if the ondelete rule is reverted.

import uuid

from app.tests._factory import core_domain

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseType, Framework, GenerationStatus, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User, UserRole


@pytest.fixture
def fk_session():
    """A session on an isolated SQLite DB with foreign keys actually enforced."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    session = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_lesson_with_attempts(db, *, n_exercises=3, n_attempts_each=2):
    """A published lesson with exercises and recorded learner attempts."""
    user = User(
        email=f"learner-{uuid.uuid4().hex[:8]}@domain.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner",
        experience_level=ExperienceLevel.fresher,
        target_role="Python Developer",
        role=UserRole.user,
        is_active=True,
    )
    db.add(user)
    db.commit()

    tech = Technology(name="Python", slug=f"python-{uuid.uuid4().hex[:8]}")
    db.add(tech)
    db.commit()
    fw = Framework(domain_id=core_domain(db, tech).id, name="Basics", slug=f"basics-{uuid.uuid4().hex[:8]}")
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id,
        title="Loops",
        slug=f"loops-{uuid.uuid4().hex[:8]}",
        # DRAFT, not published: after the draft-first change (2026-08-06) generation only
        # writes live content on a lesson with no audience. The published-lesson guarantee
        # now lives at the publish/restore boundary — see
        # test_draft_first_learner_safety.py.
        status=ContentStatus.draft,
        generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()

    exercises = []
    for i in range(n_exercises):
        ex = Exercise(
            lesson_id=lesson.id,
            exercise_type=ExerciseType.mcq,
            question=f"Question {i}?",
            answer="a",
            order_index=i,
        )
        db.add(ex)
        exercises.append(ex)
    db.commit()

    for ex in exercises:
        for j in range(n_attempts_each):
            db.add(ExerciseAttempt(
                user_id=user.id,
                exercise_id=ex.id,
                lesson_id=lesson.id,
                is_correct=(j % 2 == 0),
                answer="a",
            ))
    db.commit()

    return user, lesson, exercises


def test_exercise_id_is_nullable_with_set_null():
    """Cheap guard: the ondelete rule is the whole fix, so assert it directly.

    A behavioural test can be made to pass by an engine that ignores constraints;
    this one cannot.
    """
    column = ExerciseAttempt.__table__.c.exercise_id
    assert column.nullable is True, "exercise_id must be nullable to survive its exercise"

    fk = next(iter(column.foreign_keys))
    assert fk.ondelete == "SET NULL", (
        "exercise_attempts.exercise_id must be ON DELETE SET NULL. CASCADE here "
        "destroys learner history every time a lesson is regenerated."
    )


def test_deleting_an_exercise_orphans_rather_than_deletes_attempts(fk_session):
    _user, _lesson, exercises = _seed_lesson_with_attempts(fk_session, n_exercises=2, n_attempts_each=3)
    target = exercises[0]

    fk_session.delete(target)
    fk_session.commit()

    surviving = fk_session.query(ExerciseAttempt).count()
    assert surviving == 6, "attempts must not be deleted along with their exercise"

    orphaned = (
        fk_session.query(ExerciseAttempt)
        .filter(ExerciseAttempt.exercise_id.is_(None))
        .count()
    )
    assert orphaned == 3, "the deleted exercise's attempts should be orphaned, not removed"


def test_regeneration_preserves_every_attempt(fk_session):
    """Reproduces what `_persist_exercises_step` does: bulk-delete then re-insert."""
    _user, lesson, _exercises = _seed_lesson_with_attempts(fk_session, n_exercises=3, n_attempts_each=2)
    before = fk_session.query(ExerciseAttempt).count()
    assert before == 6

    # The exact shape of the workflow's persistence step prior to slot-keyed upsert.
    fk_session.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
    fk_session.commit()
    for i in range(3):
        fk_session.add(Exercise(
            lesson_id=lesson.id,
            exercise_type=ExerciseType.mcq,
            question=f"Rewritten question {i}?",
            answer="b",
            order_index=i,
        ))
    fk_session.commit()

    after = fk_session.query(ExerciseAttempt).count()
    assert after == before, "regeneration must not reduce the attempt count"


def test_orphaned_attempts_still_count_toward_accuracy(fk_session):
    """The aggregate that would silently understate a learner's history.

    Progress summary and achievement sync aggregate attempts filtered on user_id
    alone. If either grew a join to `exercises`, orphans would vanish from a
    learner's stats — this asserts the aggregate stays exercise-independent.
    """
    user, lesson, exercises = _seed_lesson_with_attempts(fk_session, n_exercises=2, n_attempts_each=2)

    fk_session.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
    fk_session.commit()

    total, correct = fk_session.execute(
        select(
            func.count(ExerciseAttempt.id),
            func.count(ExerciseAttempt.id).filter(ExerciseAttempt.is_correct.is_(True)),
        ).where(ExerciseAttempt.user_id == user.id)
    ).one()

    assert total == 4, "orphaned attempts must remain visible to progress aggregates"
    assert correct == 2
