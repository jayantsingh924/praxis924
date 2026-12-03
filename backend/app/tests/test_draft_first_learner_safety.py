# Praxis924 — learner-safety guarantees at the DRAFT-FIRST mutation boundary.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# ADR-0010 guaranteed that regenerating a lesson never destroys learner attempts. Those
# guarantees were written when generation itself mutated live content. After the
# draft-first change (2026-08-06) generation no longer touches a published lesson at all:
#
#     published lesson → generate → DRAFT (live untouched) → publish → live changes
#
# So the learner-visible mutation point MOVED, and the contract tests move with it. The
# specification changed; the implementation is behaving as designed. This suite proves the
# same protections at the two paths that can now change what a learner sees:
# publishing a draft, and restoring a revision.

import json
import re
import uuid

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseType, Framework, GenerationStatus, LessonRevision, LessonSection, SectionType, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.services.lesson_revisions import discard_draft, get_open_draft, publish_draft, restore_revision, save_draft, snapshot_lesson
from app.tests._factory import core_domain


@pytest.fixture
def wf_db():
    """An isolated SQLite session with foreign keys ENFORCED — same shape as
    `test_attempt_preservation.fk_session`. FK enforcement is the point: an assertion that
    attempts survive is worthless on a DB that silently ignores the constraint."""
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


@pytest.fixture
def workflow_db(monkeypatch):
    """The workflow module's own `SessionLocal`, pointed at an isolated engine, so the
    tests below can drive the REAL generation persistence steps rather than a stand-in.

    `statements` records every SQL string the engine executes — that is how a DELETE
    against live content is caught even if the row counts happen to come out right.
    """
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(gw, "SessionLocal", factory)

    statements: list = []

    @event.listens_for(engine, "before_cursor_execute")
    def _capture(_conn, _cursor, statement, _params, _context, _executemany):
        statements.append(statement)

    session = factory()
    try:
        yield session, statements
    finally:
        session.close()
        engine.dispose()


def _seed_published_lesson_with_attempts(db, *, n_exercises: int = 3, n_attempts_each: int = 2):
    """A PUBLISHED lesson with slot-keyed exercises and recorded learner attempts —
    the only state in which draft-first applies."""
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
        status=ContentStatus.published,
        generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()

    db.add(LessonSection(
        lesson_id=lesson.id, section_type=SectionType.main_explanation,
        content="LIVE explanation the learner is reading.", order_index=0,
    ))
    exercises = []
    for i in range(n_exercises):
        ex = Exercise(
            lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key=f"mcq.std.0{i}",
            question=f"LIVE question {i}?", options=json.dumps(["a", "b"]), answer="a",
            order_index=i,
        )
        db.add(ex)
        exercises.append(ex)
    db.commit()

    for ex in exercises:
        for j in range(n_attempts_each):
            db.add(ExerciseAttempt(
                user_id=user.id, exercise_id=ex.id, lesson_id=lesson.id,
                is_correct=(j % 2 == 0), answer="a",
            ))
    db.commit()
    return lesson, exercises, user


def _proposed_payload(exercises):
    """What a generation would propose: same slots, different wording."""
    return [
        {
            "slot_key": ex.slot_key, "exercise_type": "mcq",
            "question": f"DRAFT question for {ex.slot_key}?",
            "options": json.dumps(["a", "b"]), "answer": "b",
            "solution": "because b", "objective": "obj", "order_index": i,
        }
        for i, ex in enumerate(exercises)
    ]


def test_generating_a_draft_does_not_modify_the_live_published_lesson(wf_db):
    """The core of the rule: AI proposes, it does not overwrite. Nothing a learner can
    see may change until an author publishes."""
    lesson, exercises, _ = _seed_published_lesson_with_attempts(wf_db)
    live_questions = {e.slot_key: e.question for e in exercises}
    live_ids = {e.id for e in exercises}
    attempts_before = wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count()

    save_draft(
        wf_db, lesson.id,
        sections=[{"section_type": "main_explanation", "content": "DRAFT explanation.",
                   "score": 8, "rounds": 0, "order_index": 0}],
        exercises=_proposed_payload(exercises),
    )

    wf_db.expire_all()
    live_now = wf_db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    assert {e.slot_key: e.question for e in live_now} == live_questions, \
        "generating a draft must not change a single live question"
    assert {e.id for e in live_now} == live_ids, "live exercise rows must keep their identity"
    section = wf_db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).one()
    assert section.content == "LIVE explanation the learner is reading.", \
        "the live section text must be untouched while a draft exists"
    assert wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count() == attempts_before
    assert get_open_draft(wf_db, lesson.id) is not None, "the proposal must be waiting for review"


def test_ai_regeneration_of_a_published_lesson_leaves_the_live_lesson_untouched(workflow_db):
    """FLOW A, driven through the REAL persistence steps (`_persist_sections_step` /
    `_persist_exercises_step`), not through `save_draft` directly.

    This is the test that actually protects the rule. Asserting on `save_draft` only
    proves the draft mechanism works; it says nothing about whether *generation* still
    routes into it. Someone restoring a write-through branch in the workflow would leave
    the mechanism-level test green and destroy published content — which is the exact
    accident this whole change came from.
    """
    db, statements = workflow_db
    lesson, exercises, _ = _seed_published_lesson_with_attempts(db)
    live_questions = {e.slot_key: e.question for e in exercises}
    live_ids = {e.id for e in exercises}
    attempts_before = db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count()
    del statements[:]  # only what regeneration itself issues is interesting

    gw._persist_sections_step(str(lesson.id), [
        {"section_type": "main_explanation", "content": "REGENERATED explanation.",
         "score": 9, "rounds": 1, "order_index": 0},
    ])
    slot_results = [
        ({"slot_key": ex.slot_key, "type": "mcq", "kind": "mcq", "kind_label": "MCQ",
          "objective": "obj"},
         [{"question": f"REGENERATED question for {ex.slot_key}?",
           "options": ["a", "b", "c", "d"], "answer": "b", "solution": "because b"}])
        for ex in exercises
    ]
    gw._persist_exercises_step(str(lesson.id), lesson.title, slot_results)

    db.expire_all()
    # Match "DELETE FROM <table>", not a bare "DELETE" — every SELECT on content_items
    # carries a `content_items_deleted_at` column label and would false-positive.
    deleted_tables = {
        m.group(1).lower()
        for m in (re.match(r"\s*DELETE FROM\s+(\w+)", s, re.I) for s in statements) if m
    }
    assert not (deleted_tables & {"exercises", "lesson_sections", "exercise_attempts"}), (
        f"regeneration deleted live learner-facing rows: {deleted_tables}"
    )
    live_now = db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    assert {e.slot_key: e.question for e in live_now} == live_questions, \
        "the live questions a learner is answering must be unchanged"
    assert {e.id for e in live_now} == live_ids
    section = db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).one()
    assert section.content == "LIVE explanation the learner is reading.", \
        "regeneration must not overwrite published teaching"
    assert db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count() == attempts_before, \
        "ADR-0010's guarantee, unchanged: learner attempts survive regeneration"

    draft = get_open_draft(db, lesson.id)
    assert draft is not None, "regeneration must leave a draft for the author to review"
    assert any("REGENERATED" in (s.get("content") or "") for s in (draft.sections or [])), \
        "the generated sections must actually be in the draft, not discarded"
    assert len(draft.exercises or []) == len(exercises), \
        "every generated exercise must be in the draft"


def test_publishing_a_draft_preserves_learner_attempts(wf_db):
    """THE moved guarantee (was ADR-0010's regeneration test). Publishing is now the
    learner-visible mutation, so it is where attempt survival must be proven."""
    lesson, exercises, _ = _seed_published_lesson_with_attempts(wf_db)
    ids_before = {e.slot_key: e.id for e in exercises}
    attempts_before = wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count()
    revisions_before = wf_db.query(LessonRevision).filter(LessonRevision.lesson_id == lesson.id).count()

    draft = save_draft(
        wf_db, lesson.id,
        sections=[{"section_type": "main_explanation", "content": "DRAFT explanation.",
                   "score": 8, "rounds": 0, "order_index": 0}],
        exercises=_proposed_payload(exercises),
    )
    publish_draft(wf_db, lesson.id, draft.id)

    wf_db.expire_all()
    live_now = wf_db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    assert len(live_now) == len(exercises), "publishing must not add or drop planned slots"
    assert {e.slot_key: e.id for e in live_now} == ids_before, \
        "exercise PRIMARY KEYS must survive publication — attempts reference them"
    assert all(e.question.startswith("DRAFT question") for e in live_now), \
        "the draft's wording must actually be live after publishing"
    assert wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count() == attempts_before, \
        "publishing a draft must never delete a learner's attempt history"
    assert all(a.exercise_id is not None
               for a in wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).all()), \
        "no attempt may be orphaned by publication"
    assert get_open_draft(wf_db, lesson.id) is None, "a published draft is no longer waiting"
    assert wf_db.query(LessonRevision).filter(LessonRevision.lesson_id == lesson.id).count() > revisions_before, \
        "publishing must snapshot what was live, so it can be undone"


def test_restoring_a_revision_preserves_learner_attempts(wf_db):
    """Restore is the other learner-visible mutation path, so it carries the same
    guarantee — and an author must be able to undo a publication."""
    lesson, exercises, _ = _seed_published_lesson_with_attempts(wf_db)
    ids_before = {e.slot_key: e.id for e in exercises}
    attempts_before = wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count()

    before_publish = snapshot_lesson(wf_db, lesson.id, reason="manual_edit")
    wf_db.commit()
    draft = save_draft(
        wf_db, lesson.id,
        sections=[{"section_type": "main_explanation", "content": "DRAFT explanation.",
                   "score": 8, "rounds": 0, "order_index": 0}],
        exercises=_proposed_payload(exercises),
    )
    publish_draft(wf_db, lesson.id, draft.id)

    restore_revision(wf_db, lesson.id, before_publish.id)

    wf_db.expire_all()
    live_now = wf_db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    assert {e.slot_key: e.id for e in live_now} == ids_before, \
        "restore must reuse the same exercise rows, never recreate them"
    assert all(e.question.startswith("LIVE question") for e in live_now), \
        "restoring must bring back the wording that was live before"
    section = wf_db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).one()
    assert section.content == "LIVE explanation the learner is reading."
    assert wf_db.query(ExerciseAttempt).filter(ExerciseAttempt.lesson_id == lesson.id).count() == attempts_before, \
        "restoring must never delete a learner's attempt history"


def test_a_draft_survives_until_an_author_acts_on_it(wf_db):
    """The real author workflow: generate today, come back tomorrow, publish then. A
    draft is durable state, not a transient in a browser session."""
    lesson, exercises, _ = _seed_published_lesson_with_attempts(wf_db)
    draft = save_draft(
        wf_db, lesson.id,
        sections=[{"section_type": "main_explanation", "content": "DRAFT explanation.",
                   "score": 8, "rounds": 0, "order_index": 0}],
        exercises=_proposed_payload(exercises),
    )
    draft_id = draft.id

    # A new session, as if the admin closed the browser and returned later.
    wf_db.expire_all()
    still_there = get_open_draft(wf_db, lesson.id)
    assert still_there is not None and still_there.id == draft_id, \
        "a draft must still be waiting when the author comes back"

    publish_draft(wf_db, lesson.id, draft_id)
    wf_db.expire_all()
    live_now = wf_db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    assert all(e.question.startswith("DRAFT question") for e in live_now), \
        "publishing tomorrow must deliver exactly what was proposed today"


def test_discarding_a_draft_leaves_the_live_lesson_untouched(wf_db):
    """Discard is the only destructive action in the workspace, and it must destroy only
    the proposal."""
    lesson, exercises, _ = _seed_published_lesson_with_attempts(wf_db)
    live_questions = {e.slot_key: e.question for e in exercises}

    draft = save_draft(
        wf_db, lesson.id,
        sections=[{"section_type": "main_explanation", "content": "DRAFT explanation.",
                   "score": 8, "rounds": 0, "order_index": 0}],
        exercises=_proposed_payload(exercises),
    )
    assert discard_draft(wf_db, lesson.id, draft.id) is True

    wf_db.expire_all()
    live_now = wf_db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    assert {e.slot_key: e.question for e in live_now} == live_questions
    assert get_open_draft(wf_db, lesson.id) is None
    section = wf_db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).one()
    assert section.content == "LIVE explanation the learner is reading."
