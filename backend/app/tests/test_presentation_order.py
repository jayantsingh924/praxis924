# Praxis924 — presentation order is allocated, never assumed (Batch B).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The bug this fixes was found in production on 2026-07-18: regenerating a lesson
# that still carries legacy fill_blank/calculation exercises put two rows on each
# of positions 3-6, because both persistence paths assumed a lesson's positions
# start at 0 and run contiguously. Neither raised anything — order_index is not
# unique — so the only symptom was an ambiguous reading order.
#
# These tests pin the allocator's behaviour AND the property that matters at the
# call sites: after any persistence, a lesson's positions are unique.

import json

from app.tests._factory import core_domain
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, ExerciseType, Framework, GenerationStatus, Technology
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.presentation_order import allocate_presentation_order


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
        # writes live content on a lesson with no audience. This file is about slot
        # PRESENTATION ORDER, not about the publish boundary — see
        # test_draft_first_learner_safety.py for that.
        status=ContentStatus.draft, generation_status=GenerationStatus.generated,
    )
    db.add(lesson)
    db.commit()
    return lesson


def _add_legacy(db, lesson, kinds_and_positions):
    """Exercises as they exist on a pre-Stage-2 lesson: legacy kinds, backfilled
    slot keys, occupying positions the planner will also want."""
    for kind, pos in kinds_and_positions:
        db.add(Exercise(
            lesson_id=lesson.id, exercise_type=kind,
            slot_key=f"{kind.value}.std.{pos:02d}",
            question=f"legacy {kind.value} {pos}?", options=json.dumps(["a", "b"]),
            answer="a", order_index=pos,
        ))
    db.commit()


def _slots(n):
    return [
        {"slot_key": f"mcq.std.{i:02d}", "kind": "mcq",
         "kind_label": "multiple-choice (MCQ)", "objective": f"LO{i}"}
        for i in range(n)
    ]


def _item(text):
    return {"question": f"{text}?", "options": ["a", "b", "c", "d"],
            "answer": "a", "solution": f"because {text}"}


def _persist(lesson, slots, prefix="Q"):
    gw._persist_exercises_step(
        str(lesson.id), lesson.title,
        [(s, [_item(f"{prefix} {s['slot_key']}")]) for s in slots],
    )


def _positions(db, lesson):
    return sorted(
        e.order_index for e in db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    )


# ── the allocator itself ────────────────────────────────────────────────────

def test_an_empty_lesson_starts_at_zero(wf_db):
    lesson = _seed_lesson(wf_db)
    allocator = allocate_presentation_order(wf_db, lesson.id)
    assert [allocator.next() for _ in range(3)] == [0, 1, 2]


def test_allocation_continues_past_the_highest_existing_position(wf_db):
    lesson = _seed_lesson(wf_db)
    _add_legacy(wf_db, lesson, [(ExerciseType.fill_blank, 3), (ExerciseType.calculation, 6)])
    allocator = allocate_presentation_order(wf_db, lesson.id)
    assert [allocator.next() for _ in range(2)] == [7, 8], (
        "allocation must continue past MAX, not past the COUNT — the count is 2 here "
        "while positions 3 and 6 are taken, which is exactly the old bug"
    )


def test_admin_authored_exercises_occupy_positions_too(wf_db):
    """A NULL slot_key means regeneration ignores the exercise, not that it is
    invisible on the page. It still sits somewhere in the reading order."""
    lesson = _seed_lesson(wf_db)
    wf_db.add(Exercise(
        lesson_id=lesson.id, exercise_type=ExerciseType.mcq, slot_key=None,
        question="admin-written?", options=json.dumps(["a"]), answer="a", order_index=11,
    ))
    wf_db.commit()

    allocator = allocate_presentation_order(wf_db, lesson.id)
    assert allocator.next() == 12


# ── the call sites ──────────────────────────────────────────────────────────

def test_generating_onto_a_lesson_with_legacy_kinds_produces_no_collisions(wf_db):
    """The production reproduction. Before this fix, the new mcq slots landed on
    positions 3-6 which the legacy rows already held."""
    lesson = _seed_lesson(wf_db)
    _add_legacy(wf_db, lesson, [
        (ExerciseType.fill_blank, 3), (ExerciseType.fill_blank, 4),
        (ExerciseType.calculation, 5), (ExerciseType.calculation, 6),
    ])

    _persist(lesson, _slots(10))

    positions = _positions(wf_db, lesson)
    assert len(positions) == len(set(positions)), (
        f"duplicate presentation positions {positions} — two exercises claim the same "
        "place in the lesson and the reading order is decided arbitrarily"
    )


def test_fill_gaps_onto_non_contiguous_positions_produces_no_collisions(wf_db):
    """The second call site, which had the same bug in a different disguise: it
    passed the exercise COUNT as a starting position."""
    lesson = _seed_lesson(wf_db)
    _add_legacy(wf_db, lesson, [(ExerciseType.fill_blank, 8), (ExerciseType.calculation, 9)])

    gw._persist_fill_exercises_step(
        str(lesson.id), lesson.title,
        [(s, [_item(f"Fill {s['slot_key']}")]) for s in _slots(3)],
    )

    positions = _positions(wf_db, lesson)
    assert positions == [0, 1, 2, 8, 9] or len(positions) == len(set(positions)), (
        f"duplicate positions after fill-gaps: {positions}"
    )
    assert len(positions) == len(set(positions))


def test_regeneration_does_not_move_existing_exercises(wf_db):
    """Updates must not consume positions. If they did, every regeneration would
    renumber the lesson and quietly undo an admin's reordering."""
    lesson = _seed_lesson(wf_db)
    slots = _slots(3)
    _persist(lesson, slots, "First")
    before = {e.slot_key: e.order_index for e in wf_db.query(Exercise).all()}

    _persist(lesson, slots, "Second")
    wf_db.expire_all()

    after = {e.slot_key: e.order_index for e in wf_db.query(Exercise).all()}
    assert after == before, "regeneration renumbered existing exercises"


def test_a_skipped_slot_does_not_burn_a_position(wf_db):
    """A slot whose generation failed writes nothing, so it must not consume a
    position either — otherwise the lesson develops gaps that look like deleted
    exercises."""
    lesson = _seed_lesson(wf_db)
    slots = _slots(3)

    gw._persist_exercises_step(
        str(lesson.id), lesson.title,
        [
            (slots[0], [_item("ok 0")]),
            (slots[1], []),                # failed generation
            (slots[2], [_item("ok 2")]),
        ],
    )

    assert _positions(wf_db, lesson) == [0, 1], (
        "a failed slot consumed a presentation position, leaving a gap"
    )


def test_no_persistence_path_computes_an_exercise_order_index_itself():
    """The allocator is meant to be the single authority (Batch B's whole point):
    a third persistence path deriving positions its own way is how this bug
    returns. Same AST-check pattern as test_llm_runnable.py's provider ban.

    Scoped to `Exercise(...)` deliberately. `LessonSection` also carries an
    order_index and is deliberately excluded: sections are a fixed plan of four,
    persisted by delete-and-reinsert, with no legacy rows and no admin
    reordering — none of the conditions that make exercise ordering hazardous.
    """
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(gw))
    offenders = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Exercise"):
            continue
        for kw in node.keywords:
            if kw.arg != "order_index":
                continue
            # The only sanctioned form: <allocator>.next()
            ok = (
                isinstance(kw.value, ast.Call)
                and isinstance(kw.value.func, ast.Attribute)
                and kw.value.func.attr == "next"
            )
            if not ok:
                offenders.append(f"line {node.lineno}: Exercise(order_index={ast.unparse(kw.value)})")

    assert not offenders, (
        f"{offenders} assigns an Exercise's order_index without the allocator. Use "
        "allocate_presentation_order() — see app/domains/curriculum/services/presentation_order.py for why."
    )
