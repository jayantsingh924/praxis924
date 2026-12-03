# Praxis924 — attempts carry the snapshot they were answered against (Stage 3, Commit 4).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# This is the commit where Stage 3 delivers what Stage 1 could not: Stage 1 kept
# the attempt row alive, Stage 2 kept it attached to the right exercise, and this
# keeps it attached to the right QUESTION. Task 3.6 is the payoff test.

import json

from app.tests._factory import core_domain
import uuid

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseRevision, ExerciseType, Framework, GenerationStatus, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.learning.repositories.progress_repository import progress_repository
from app.domains.curriculum.workflows import generation_workflow as gw


@pytest.fixture
def fk_db(monkeypatch):
    """FK enforcement on, so the SET NULL rules are real rather than assumed."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(gw, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed(db):
    user = User(
        email=f"l-{uuid.uuid4().hex[:8]}@d.com", password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.user, is_active=True,
    )
    db.add(user)
    tech = Technology(name="Python", slug=f"py-{uuid.uuid4().hex[:8]}")
    db.add(tech)
    db.commit()
    fw = Framework(domain_id=core_domain(db, tech).id, name="Basics", slug=f"b-{uuid.uuid4().hex[:8]}")
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Loops", slug=f"l-{uuid.uuid4().hex[:8]}",
        # DRAFT, not published: after the draft-first change (2026-08-06) generation only
        # writes live content on a lesson with no audience. The published-lesson guarantee
        # now lives at the publish/restore boundary — see
        # test_draft_first_learner_safety.py.
        status=ContentStatus.draft, generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()
    return user, lesson


def _slot(i=0):
    return {"slot_key": f"mcq.std.{i:02d}", "kind": "mcq",
            "kind_label": "multiple-choice (MCQ)", "objective": f"LO{i}"}


def _item(text):
    return {"question": f"{text}?", "options": ["a", "b", "c", "d"],
            "answer": "a", "solution": f"because {text}"}


def _persist(lesson, text):
    gw._persist_exercises_step(str(lesson.id), lesson.title, [(_slot(), [_item(text)])])


# ── the column's shape ──────────────────────────────────────────────────────

def test_revision_link_is_nullable_and_set_null():
    col = ExerciseAttempt.__table__.c.exercise_revision_id
    assert col.nullable is True, (
        "NULL is a real state — attempts recorded before Stage 3 have no snapshot"
    )
    fk = next(iter(col.foreign_keys))
    assert fk.ondelete == "SET NULL", (
        "CASCADE here would delete learner attempts when a revision is removed, "
        "reintroducing the Stage 1 data loss through a new door"
    )


# ── recording an attempt ────────────────────────────────────────────────────

def test_recording_an_attempt_links_it_to_the_current_revision(fk_db):
    user, lesson = _seed(fk_db)
    _persist(lesson, "Original")
    ex = fk_db.query(Exercise).one()

    att = progress_repository.record_attempt(
        fk_db, user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
        is_correct=True, answer="a",
    )

    assert att.exercise_revision_id is not None
    rev = fk_db.query(ExerciseRevision).filter(ExerciseRevision.id == att.exercise_revision_id).one()
    assert rev.question == ex.question


def test_an_attempt_against_a_pre_stage_3_exercise_still_gets_a_snapshot(fk_db):
    """The 500+ exercises that predate this table have no revision until someone
    regenerates their lesson. A learner attempting one today is reading real
    content, so the snapshot is created then — recording present truth, not
    inventing past history."""
    user, lesson = _seed(fk_db)
    legacy = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
        question="Legacy question?", options=json.dumps(["a", "b"]), answer="a", order_index=0,
    )
    fk_db.add(legacy)
    fk_db.commit()
    assert fk_db.query(ExerciseRevision).count() == 0

    att = progress_repository.record_attempt(
        fk_db, user_id=user.id, exercise_id=legacy.id, lesson_id=lesson.id,
        is_correct=False, answer="b",
    )

    assert att.exercise_revision_id is not None
    assert fk_db.query(ExerciseRevision).one().question == "Legacy question?"


def test_many_attempts_against_unchanged_content_share_one_revision(fk_db):
    """Design D3 chose a revision table over denormalizing onto each attempt
    precisely so storage scales with content churn, not with submissions. If
    every attempt minted a row, that choice would have bought nothing."""
    user, lesson = _seed(fk_db)
    _persist(lesson, "Original")
    ex = fk_db.query(Exercise).one()

    ids = {
        progress_repository.record_attempt(
            fk_db, user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
            is_correct=(i % 2 == 0), answer="a",
        ).exercise_revision_id
        for i in range(5)
    }

    assert len(ids) == 1, "five attempts against identical content must share one revision"
    assert fk_db.query(ExerciseRevision).count() == 1


# ── 3.6: the payoff ─────────────────────────────────────────────────────────

def test_an_attempt_still_reads_its_original_question_after_a_rewrite(fk_db):
    """Task 3.6 — what Stages 1 and 2 could not deliver on their own. Stage 1 kept
    the row, Stage 2 kept it on the right exercise, and this keeps it on the right
    question."""
    user, lesson = _seed(fk_db)
    _persist(lesson, "Original")
    ex = fk_db.query(Exercise).one()

    att = progress_repository.record_attempt(
        fk_db, user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
        is_correct=True, answer="a",
    )
    original_question = ex.question

    _persist(lesson, "Completely rewritten")
    fk_db.expire_all()

    ex_now = fk_db.query(Exercise).one()
    assert ex_now.id == ex.id, "Stage 2: same row"
    assert ex_now.question != original_question, "the exercise really was rewritten"

    att_now = fk_db.query(ExerciseAttempt).one()
    rev = fk_db.query(ExerciseRevision).filter(ExerciseRevision.id == att_now.exercise_revision_id).one()
    assert rev.question == original_question, (
        "the attempt now reads the rewritten question — history has been silently "
        "rewritten, which is the entire failure Stage 3 exists to prevent"
    )


def test_the_attempt_survives_deletion_of_its_exercise_and_keeps_the_snapshot(fk_db):
    """Both references are SET NULL, but they are independent: losing the exercise
    must not lose the question. This is the state a v2 reset leaves behind for any
    attempt it does not explicitly delete."""
    user, lesson = _seed(fk_db)
    _persist(lesson, "Original")
    ex = fk_db.query(Exercise).one()
    progress_repository.record_attempt(
        fk_db, user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
        is_correct=True, answer="a",
    )

    fk_db.delete(ex)
    fk_db.commit()

    att = fk_db.query(ExerciseAttempt).one()
    assert att.exercise_id is None, "Stage 1: the attempt outlives its exercise"
    assert att.exercise_revision_id is not None, (
        "the snapshot must outlive the exercise too, or the attempt becomes unreadable"
    )
    rev = fk_db.query(ExerciseRevision).filter(ExerciseRevision.id == att.exercise_revision_id).one()
    assert rev.question == "Original?"
    assert rev.exercise_id is None


# ── the answer matters more than the snapshot ───────────────────────────────

def test_a_revision_failure_does_not_cost_the_learner_their_attempt(fk_db, monkeypatch):
    """Degrade, don't fail. An attempt with a NULL revision renders as 'question no
    longer available'; a 500 loses the submission the learner just made."""
    user, lesson = _seed(fk_db)
    _persist(lesson, "Original")
    ex = fk_db.query(Exercise).one()

    import app.domains.learning.repositories.progress_repository as repo_module

    def _boom(*_args, **_kwargs):
        raise RuntimeError("revision store unavailable")

    monkeypatch.setattr(repo_module, "current_revision_id", _boom)

    att = progress_repository.record_attempt(
        fk_db, user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
        is_correct=True, answer="a",
    )

    assert att.id is not None, "the attempt must be recorded even when snapshotting fails"
    assert att.exercise_revision_id is None
