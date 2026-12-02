# Praxis924 — revisions are created on persistence, deduped by content (Stage 3, Commit 3).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Commit 2 built the table; this is where rows start appearing. The two things
# that can go wrong are opposites, and both are silent:
#
#   * too few revisions — content changed and no snapshot was taken, so an
#     attempt ends up pointing at a stale question;
#   * too many revisions — identical content mints a row on every regeneration,
#     so the table grows with generation runs instead of with content churn.
#
# Neither surfaces as an error. Both are pinned here.

import json

from app.tests._factory import core_domain
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseRevision, ExerciseType, Framework, GenerationStatus, Technology
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.exercise_content_hash import content_hash
from app.domains.curriculum.services.exercise_revisions import current_revision_id, get_or_create_revision


@pytest.fixture
def wf_db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    monkeypatch.setattr(gw, "SessionLocal", factory)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _seed_lesson(db):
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
    return lesson


def _slots(n=3):
    return [
        {"slot_key": f"mcq.std.{i:02d}", "kind": "mcq",
         "kind_label": "multiple-choice (MCQ)", "objective": f"LO{i}"}
        for i in range(n)
    ]


def _item(text):
    return {"question": f"{text}?", "options": ["a", "b", "c", "d"],
            "answer": "a", "solution": f"because {text}"}


def _persist(lesson, slots, prefix):
    gw._persist_exercises_step(
        str(lesson.id), lesson.title,
        [(s, [_item(f"{prefix} {s['slot_key']}")]) for s in slots],
    )


# ── a revision is created when content is persisted ─────────────────────────

def test_generation_creates_one_revision_per_exercise(wf_db):
    lesson = _seed_lesson(wf_db)
    _persist(lesson, _slots(3), "First")

    revisions = wf_db.query(ExerciseRevision).all()
    assert len(revisions) == 3
    for rev in revisions:
        assert rev.lesson_id == lesson.id
        assert rev.slot_key is not None
        assert rev.content_hash and len(rev.content_hash) == 64


def test_the_revision_matches_the_exercise_it_snapshots(wf_db):
    """The snapshot must reproduce the exercise, not approximate it — a revision
    whose hash disagrees with its own stored content is unverifiable."""
    lesson = _seed_lesson(wf_db)
    _persist(lesson, _slots(1), "First")

    ex = wf_db.query(Exercise).one()
    rev = wf_db.query(ExerciseRevision).one()
    assert rev.question == ex.question
    assert rev.options == ex.options
    assert rev.answer == ex.answer
    assert rev.solution == ex.solution
    assert rev.objective == ex.objective
    assert rev.content_hash == content_hash(ex), "the stored hash must describe the stored content"


# ── 3.7: identical content creates nothing ──────────────────────────────────

def test_regenerating_identical_content_creates_no_new_revision(wf_db):
    """Task 3.7. Without this, the table grows with generation runs rather than
    with content churn — and 'regenerate' is a button admins press repeatedly."""
    lesson = _seed_lesson(wf_db)
    slots = _slots(3)
    _persist(lesson, slots, "Same")
    assert wf_db.query(ExerciseRevision).count() == 3

    _persist(lesson, slots, "Same")
    wf_db.expire_all()
    assert wf_db.query(ExerciseRevision).count() == 3, (
        "byte-identical regeneration minted new revisions — dedup by content hash is not holding"
    )


def test_changed_content_appends_a_revision_and_keeps_the_old_one(wf_db):
    lesson = _seed_lesson(wf_db)
    slots = _slots(1)
    _persist(lesson, slots, "First")
    first = wf_db.query(ExerciseRevision).one()
    first_id, first_question = first.id, first.question

    _persist(lesson, slots, "Rewritten")
    wf_db.expire_all()

    revisions = wf_db.query(ExerciseRevision).order_by(ExerciseRevision.created_at).all()
    assert len(revisions) == 2, "a real content change must append a revision"
    kept = wf_db.query(ExerciseRevision).filter(ExerciseRevision.id == first_id).one()
    assert kept.question == first_question, (
        "the earlier revision was mutated — revisions are immutable, and an attempt "
        "pointing at this row would now read a question the learner never saw"
    )


def test_a_partially_failed_regeneration_snapshots_only_what_changed(wf_db):
    """A slot with no valid item keeps its exercise untouched (Stage 2), so it must
    also keep its revision — no new snapshot for content that did not change."""
    lesson = _seed_lesson(wf_db)
    slots = _slots(3)
    _persist(lesson, slots, "First")

    gw._persist_exercises_step(
        str(lesson.id), lesson.title,
        [
            (slots[0], [_item("Rewritten 0")]),
            (slots[1], []),                      # generation failed for this slot
            (slots[2], [_item("First mcq.std.02")]),  # unchanged content
        ],
    )
    wf_db.expire_all()
    assert wf_db.query(ExerciseRevision).count() == 4, (
        "expected exactly one new revision: the changed slot. The failed slot and the "
        "unchanged slot must not produce snapshots."
    )


def test_the_fill_gaps_path_also_creates_revisions(wf_db):
    """There are two persistence paths and they must not diverge. Both go through
    _upsert_slot_exercise precisely so a snapshot cannot be created by one and
    forgotten by the other — pinned because 'the other path' is exactly where
    Stage 2's order_index bug survived."""
    lesson = _seed_lesson(wf_db)
    slots = _slots(3)
    _persist(lesson, slots[:1], "First")
    assert wf_db.query(ExerciseRevision).count() == 1

    # No start_order: Batch B removed it in favour of allocate_presentation_order().
    # That removal and this test were written on separate branches and merged
    # cleanly with no textual conflict — nothing but running the merged suite
    # would have caught the mismatch.
    gw._persist_fill_exercises_step(
        str(lesson.id), lesson.title,
        [(s, [_item(f"Filled {s['slot_key']}")]) for s in slots[1:]],
    )
    wf_db.expire_all()
    assert wf_db.query(ExerciseRevision).count() == 3, "fill-gaps must snapshot what it writes"

    # And the two features must hold together: revisions written by the fill path,
    # positions allocated above the existing maximum rather than restarting at 0.
    positions = sorted(e.order_index for e in wf_db.query(Exercise).all())
    assert positions == [0, 1, 2], (
        f"fill-gaps allocated {positions}; the allocator must continue from the "
        "lesson's existing maximum while revisions are still created"
    )


# ── ordering and reordering ─────────────────────────────────────────────────

def test_reordering_exercises_creates_no_revisions(wf_db):
    """order_index is presentation, not content (ADR-0010, decision 9). If it
    leaked into the hash, every admin drag would mint a revision per exercise."""
    from app.domains.curriculum.repositories.content_repository import content_repository

    lesson = _seed_lesson(wf_db)
    _persist(lesson, _slots(3), "First")
    before = wf_db.query(ExerciseRevision).count()

    reversed_ids = [e.id for e in wf_db.query(Exercise).order_by(Exercise.order_index.desc()).all()]
    content_repository.reorder_exercises(wf_db, lesson.id, reversed_ids)

    wf_db.expire_all()
    assert wf_db.query(ExerciseRevision).count() == before


# ── the lazy path: exercises that predate this table ────────────────────────

def test_an_exercise_with_no_revision_gets_one_on_demand(wf_db):
    """The 500+ exercises that existed before Stage 3 have no revisions and will
    not until someone regenerates their lesson. Resolving a current revision
    creates one from live content — recording what a learner is reading NOW,
    which is true, as opposed to backfilling old attempts, which would not be."""
    lesson = _seed_lesson(wf_db)
    legacy = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key="mcq.std.00",
        question="Pre-Stage-3 question?", options=json.dumps(["a", "b"]),
        answer="a", order_index=0,
    )
    wf_db.add(legacy)
    wf_db.commit()
    assert wf_db.query(ExerciseRevision).count() == 0

    rev_id = current_revision_id(wf_db, legacy.id)
    wf_db.commit()

    assert rev_id is not None
    rev = wf_db.query(ExerciseRevision).one()
    assert rev.id == rev_id
    assert rev.question == "Pre-Stage-3 question?"


def test_resolving_twice_returns_the_same_revision(wf_db):
    """Every attempt resolves a revision. If resolution were not idempotent, the
    table would grow per submission — the exact per-attempt duplication that
    design D3 rejected denormalization to avoid."""
    lesson = _seed_lesson(wf_db)
    _persist(lesson, _slots(1), "First")
    ex = wf_db.query(Exercise).one()

    a = current_revision_id(wf_db, ex.id)
    b = current_revision_id(wf_db, ex.id)
    wf_db.commit()

    assert a == b
    assert wf_db.query(ExerciseRevision).count() == 1


def test_resolving_for_a_missing_exercise_returns_none(wf_db):
    assert current_revision_id(wf_db, uuid.uuid4()) is None


def test_get_or_create_returns_none_for_an_unflushed_exercise(wf_db):
    """Guards the insert path: a revision needs its exercise's id, and silently
    creating one with a NULL exercise_id would produce an unattachable snapshot."""
    lesson = _seed_lesson(wf_db)
    unsaved = Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq,
        question="q?", answer="a", order_index=0,
    )
    assert get_or_create_revision(wf_db, unsaved) is None
