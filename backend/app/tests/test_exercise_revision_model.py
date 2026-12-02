# Praxis924 — the exercise_revisions table's structural contract (Stage 3, Commit 2).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Commit 2 is additive only — nothing writes revisions yet. What these tests pin
# is the shape, because the shape encodes decisions that are expensive to reverse
# once rows exist: what a revision hangs off, what happens to it when its exercise
# or lesson is deleted, and what "identical content" means for dedup.

import json

from app.tests._factory import core_domain
import uuid

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseRevision, ExerciseType, Framework, GenerationStatus, Technology
from app.domains.curriculum.services.exercise_content_hash import HASHED_FIELDS, content_hash


@pytest.fixture
def fk_session():
    """Isolated SQLite engine with foreign keys actually enforced — the shared
    fixture runs inside a transaction, where SQLite ignores PRAGMA foreign_keys,
    so delete-rule tests written against it would pass without enforcing anything."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    session = sessionmaker(autocommit=False, autoflush=False, bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed(db):
    tech = Technology(name="Python", slug=f"py-{uuid.uuid4().hex[:8]}")
    db.add(tech)
    db.commit()
    fw = Framework(domain_id=core_domain(db, tech).id, name="Basics", slug=f"b-{uuid.uuid4().hex[:8]}")
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Loops", slug=f"l-{uuid.uuid4().hex[:8]}",
        status=ContentStatus.published, generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()
    ex = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
        question="What does len() return?", options=json.dumps(["length", "type"]),
        answer="length", solution="counts items", objective="Built-ins", order_index=0,
    )
    db.add(ex)
    db.commit()
    return lesson, ex


def _revision(lesson, ex, **overrides):
    fields = {
        "exercise_type": ex.exercise_type, "question": ex.question, "options": ex.options,
        "answer": ex.answer, "solution": ex.solution, "objective": ex.objective,
    }
    fields.update(overrides)
    return ExerciseRevision(
        exercise_id=ex.id, lesson_id=lesson.id, slot_key=ex.slot_key,
        content_hash=content_hash(fields), **fields,
    )


# ── what the table stores must match what the hash covers ───────────────────

def test_revision_stores_exactly_the_hashed_field_set():
    """Storing less than is hashed makes a revision unrenderable; storing more
    lets two rows share a hash while differing in content. The two sets must be
    the same one, and this is what keeps them from drifting apart."""
    stored = {c.name for c in ExerciseRevision.__table__.columns}
    missing = set(HASHED_FIELDS) - stored
    assert not missing, (
        f"exercise_revisions is missing hashed field(s) {sorted(missing)} — a revision "
        "cannot reproduce the content its own hash was computed over."
    )


# ── delete rules: the revision must outlive the exercise ────────────────────

def test_deleting_an_exercise_orphans_its_revisions_rather_than_deleting_them(fk_session):
    """The whole point. A revision that cascaded away with its exercise would take
    the attempt's snapshot with it — reintroducing, one level up, exactly the data
    loss Stages 1 and 2 removed."""
    lesson, ex = _seed(fk_session)
    fk_session.add(_revision(lesson, ex))
    fk_session.commit()

    fk_session.delete(ex)
    fk_session.commit()

    rows = fk_session.query(ExerciseRevision).all()
    assert len(rows) == 1, "revisions must survive their exercise"
    assert rows[0].exercise_id is None, "the reference is cleared, the snapshot is kept"
    assert rows[0].question == "What does len() return?", "content must still be readable"
    assert rows[0].slot_key == "mcq.std.00", (
        "the denormalized slot_key is what keeps an orphaned revision addressable"
    )


def test_deleting_a_lesson_removes_its_revisions(fk_session):
    """Revisions are generated content, not learner data — a lesson deletion (the
    v2 baseline reset) takes them along. Contrast with attempts, which are
    learner-owned and are deleted explicitly by the reset, never by cascade."""
    lesson, ex = _seed(fk_session)
    fk_session.add(_revision(lesson, ex))
    fk_session.commit()

    fk_session.delete(lesson)
    fk_session.commit()

    assert fk_session.query(ExerciseRevision).count() == 0


def test_delete_rules_are_declared_not_incidental():
    """Cheap structural guard: a behavioural test can pass on an engine that
    ignores constraints, this one cannot."""
    ex_fk = next(iter(ExerciseRevision.__table__.c.exercise_id.foreign_keys))
    assert ex_fk.ondelete == "SET NULL", (
        "exercise_revisions.exercise_id must be SET NULL — CASCADE here destroys the "
        "snapshot an attempt points at, which is the failure Stage 3 exists to prevent."
    )
    assert ExerciseRevision.__table__.c.exercise_id.nullable is True

    lesson_fk = next(iter(ExerciseRevision.__table__.c.lesson_id.foreign_keys))
    assert lesson_fk.ondelete == "CASCADE"


# ── dedup scope ─────────────────────────────────────────────────────────────

def test_identical_content_for_one_exercise_cannot_be_stored_twice(fk_session):
    """Task 3.7's guarantee at the schema level: regenerating a slot without a real
    content change must not accumulate churn rows. The constraint is the backstop
    for the application-level check Commit 3 adds."""
    lesson, ex = _seed(fk_session)
    fk_session.add(_revision(lesson, ex))
    fk_session.commit()

    fk_session.add(_revision(lesson, ex))
    with pytest.raises(IntegrityError):
        fk_session.commit()
    fk_session.rollback()


def test_changed_content_for_the_same_exercise_is_a_new_row(fk_session):
    lesson, ex = _seed(fk_session)
    fk_session.add(_revision(lesson, ex))
    fk_session.commit()

    fk_session.add(_revision(lesson, ex, question="What does len() actually return?"))
    fk_session.commit()

    rows = fk_session.query(ExerciseRevision).all()
    assert len(rows) == 2, "a genuine content change must produce a second revision"
    assert len({r.content_hash for r in rows}) == 2


def test_the_same_content_under_two_exercises_is_two_rows(fk_session):
    """Dedup is scoped per exercise, not global. Two slots that happen to generate
    the same question are two independent histories — collapsing them would make
    one slot's revision silently serve as another's."""
    lesson, ex = _seed(fk_session)
    other = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.01",
        question=ex.question, options=ex.options, answer=ex.answer,
        solution=ex.solution, objective=ex.objective, order_index=1,
    )
    fk_session.add(other)
    fk_session.commit()

    fk_session.add(_revision(lesson, ex))
    fk_session.add(_revision(lesson, other))
    fk_session.commit()

    rows = fk_session.query(ExerciseRevision).all()
    assert len(rows) == 2
    assert rows[0].content_hash == rows[1].content_hash, "same content, deliberately not deduped"


# ── immutability ────────────────────────────────────────────────────────────

def test_no_update_path_is_introduced_for_revisions():
    """Append-only by convention, the same way ChatAuditLog is. Enforced by there
    being no update method to call — if a future repository grows one, this fails
    and the reviewer has to justify rewriting what a learner was shown."""
    from app.domains.curriculum.repositories import content_repository as module

    repo = module.content_repository
    offenders = [
        name for name in dir(repo)
        if "revision" in name.lower() and any(v in name.lower() for v in ("update", "edit", "set_"))
    ]
    assert not offenders, (
        f"{offenders} would allow editing an immutable revision. A revision records what a "
        "learner actually read; changing it rewrites their history."
    )
