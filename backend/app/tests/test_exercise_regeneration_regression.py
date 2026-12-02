# Praxis924 — slot-keyed regeneration regression suite (Stage 2, Commit 6).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The payoff tests for preserve-exercise-attempts-on-regeneration Stage 2:
# regeneration is an upsert keyed on (lesson_id, slot_key), so exercise rows —
# and the learner attempts pointing at them — survive every re-run. These tests
# drive the REAL persistence steps from generation_workflow.py (DBOS steps are
# plain callables outside a workflow) against an isolated SQLite engine, with
# `generation_workflow.SessionLocal` monkeypatched to it.

import re

from app.tests._factory import core_domain
import uuid

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise, Framework, GenerationStatus, Technology
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.core.security import get_password_hash
from app.domains.curriculum.repositories.content_repository import content_repository
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.exercise_planner import exercise_planner


@pytest.fixture
def workflow_db(monkeypatch):
    """Isolated engine + the workflow module's SessionLocal pointed at it.

    Yields (session, statements): `statements` records every SQL string the
    engine executes, so tests can assert regeneration never issues a DELETE.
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


def _seed_lesson(db) -> ContentItem:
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
    return lesson


def _plan_slot_dicts(target_count: int = 10) -> list:
    """The exact slot dicts the workflow's plan step returns — built through the
    real planner so these tests exercise the shipped identity derivation."""
    meta = exercise_planner.validate_metadata({
        "lesson_type": "programming",
        "difficulty": "beginner",
        "learning_objectives": ["LO1", "LO2", "LO3"],
        "skills": ["coding"],
    })
    slots = exercise_planner.plan_exercises(meta, target_count=target_count)
    return [
        {"slot_key": s.slot_key, "kind": s.exercise_type.value, "kind_label": s.kind_label, "objective": s.objective}
        for s in slots
    ]


def _item(text: str) -> dict:
    return {"question": f"{text}?", "options": ["a", "b", "c", "d"], "answer": "a", "solution": f"because {text}"}


def _generate(lesson, slots, *, question_prefix="Q", failing_keys=()):
    """One full-generation persistence pass over `slots`. Slots in
    `failing_keys` produce no items — the shape of an LLM outage."""
    slot_results = [
        (s, [] if s["slot_key"] in failing_keys else [_item(f"{question_prefix} {s['slot_key']}")])
        for s in slots
    ]
    return gw._persist_exercises_step(str(lesson.id), lesson.title, slot_results)


def _mapping(db, lesson) -> dict:
    return {
        e.slot_key: e.id
        for e in db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all()
    }


# ── 2.17: no DELETE, primary keys stable ────────────────────────────────────

def test_regeneration_issues_no_delete_and_keeps_primary_keys(workflow_db):
    db, statements = workflow_db
    lesson = _seed_lesson(db)
    slots = _plan_slot_dicts()

    _generate(lesson, slots, question_prefix="First")
    ids_before = _mapping(db, lesson)
    assert len(ids_before) == 10

    statements.clear()
    _generate(lesson, slots, question_prefix="Second")

    deletes = [s for s in statements if re.match(r"\s*DELETE\s+FROM\s+exercises", s, re.IGNORECASE)]
    assert not deletes, (
        "Regeneration issued a DELETE against exercises — persistence has "
        "reverted to replace-mode, which is exactly the Stage 1 data-loss bug."
    )

    db.expire_all()
    ids_after = _mapping(db, lesson)
    assert ids_after == ids_before, "regeneration must keep every exercise primary key"
    questions = {e.slot_key: e.question for e in db.query(Exercise).all()}
    assert all(q.startswith("Second") for q in questions.values()), "content must still be refreshed in place"


# ── 2.18: the plan is checkpointed, never re-derived on resume ──────────────

def test_planning_happens_inside_a_checkpointed_step_only():
    """A DBOS resume replays completed steps from checkpoints and re-executes
    only workflow-body code. Planning calls an LLM, so it must live inside a
    step — body-level planning would re-derive a (potentially different) plan
    on crash recovery and remap attempt history onto the wrong slots."""
    import inspect

    src = inspect.getsource(gw)
    for step_name in ("_plan_exercises_step", "_fill_gaps_plan_step"):
        assert re.search(rf"@DBOS\.step\(\)\s*\ndef {step_name}\(", src), (
            f"{step_name} must be decorated @DBOS.step() so a resumed workflow "
            "replays its checkpointed plan instead of re-planning."
        )

    def workflow_body(name: str) -> str:
        start = src.index(f"def {name}(")
        nxt = src.find("\n@DBOS", start)
        return src[start:nxt if nxt != -1 else len(src)]

    for wf in ("generate_lesson_workflow", "fill_gaps_workflow"):
        body = workflow_body(wf)
        for banned in ("llm_service.extract_lesson_metadata(", "exercise_planner.plan_exercises("):
            assert banned not in body, (
                f"{wf} calls {banned.rstrip('(')} in its body — planning escaped "
                "its checkpointed step and will re-run on crash recovery."
            )


# ── 2.19: admin reorder is curation, not identity ───────────────────────────

def test_reorder_leaves_slot_keys_unchanged(workflow_db):
    db, _ = workflow_db
    lesson = _seed_lesson(db)
    _generate(lesson, _plan_slot_dicts())

    before = {e.id: e.slot_key for e in db.query(Exercise).all()}
    reversed_ids = [e.id for e in db.query(Exercise).order_by(Exercise.order_index.desc()).all()]

    # The PATCH /admin/content/{id}/exercises/reorder route is a thin delegate
    # to this repository call (admin.py:1161).
    content_repository.reorder_exercises(db, lesson.id, reversed_ids)

    db.expire_all()
    after = {e.id: e.slot_key for e in db.query(Exercise).all()}
    assert after == before, "reordering must never rewrite slot_key — order_index is curation, slot_key is identity"
    orders = [e.order_index for e in db.query(Exercise).order_by(Exercise.order_index).all()]
    assert orders == list(range(10)), "reorder itself must still have taken effect"


# ── 2.20: live count == planned slot count, even through failures ───────────

def test_live_count_equals_planned_count_across_regen_and_partial_failure(workflow_db):
    db, _ = workflow_db
    lesson = _seed_lesson(db)
    slots = _plan_slot_dicts()

    assert _generate(lesson, slots) == 10

    # A regeneration where 3 slots fail and 1 returns quota-placeholder junk:
    # every failing slot keeps its previous exercise, so the lesson is never
    # left one short — and junk never overwrites a good exercise.
    failing = {slots[2]["slot_key"], slots[5]["slot_key"], slots[9]["slot_key"]}
    slot_results = [
        (s, [] if s["slot_key"] in failing
         else [{**_item("junk"), "solution": "Configure HF_TOKEN to enable AI generation"}] if s is slots[7]
         else [_item(f"Regen {s['slot_key']}")])
        for s in slots
    ]
    live = gw._persist_exercises_step(str(lesson.id), lesson.title, slot_results)
    assert live == 10, "a partially-failed regeneration must leave the lesson exactly at its planned count"

    db.expire_all()
    survivors = {e.slot_key: e.question for e in db.query(Exercise).all()}
    assert survivors[slots[7]["slot_key"]].startswith("Q "), "placeholder junk must not overwrite a real exercise"
    for key in failing:
        assert survivors[key].startswith("Q "), "a failed slot must keep its previous exercise untouched"


def test_fill_gaps_detects_and_fills_exactly_the_missing_slots(workflow_db, monkeypatch):
    db, _ = workflow_db
    lesson = _seed_lesson(db)
    slots = _plan_slot_dicts()

    # First generation loses 2 slots to an outage: lesson sits at 8/10.
    failed = {slots[3]["slot_key"], slots[8]["slot_key"]}
    _generate(lesson, slots, failing_keys=failed)
    assert db.query(Exercise).count() == 8

    monkeypatch.setattr(
        gw.llm_service, "extract_lesson_metadata",
        lambda _title, _content: {
            "lesson_type": "programming", "difficulty": "beginner",
            "learning_objectives": ["LO1", "LO2", "LO3"], "skills": ["coding"],
        },
    )
    plan = gw._fill_gaps_plan_step(str(lesson.id))
    assert {s["slot_key"] for s in plan["missing_slots"]} == failed, (
        "fill-gaps must target exactly the empty slot keys — not per-type counts"
    )

    added = gw._persist_fill_exercises_step(
        str(lesson.id), lesson.title,
        [(s, [_item(f"Fill {s['slot_key']}")]) for s in plan["missing_slots"]],
    )
    assert added == 2
    db.expire_all()
    assert db.query(Exercise).count() == 10, "after fill-gaps the lesson holds exactly its planned slot count"


# ── 2.21: attempts still resolve to the same exercise row ───────────────────

def test_attempts_resolve_to_the_same_exercise_after_regeneration(workflow_db):
    db, _ = workflow_db
    lesson = _seed_lesson(db)
    _generate(lesson, _plan_slot_dicts(), question_prefix="Original")

    user = User(
        email=f"learner-{uuid.uuid4().hex[:8]}@domain.com",
        password_hash=get_password_hash("strongPassword123!"),
        full_name="Learner", experience_level=ExperienceLevel.fresher,
        target_role="Python Developer", role=UserRole.user, is_active=True,
    )
    db.add(user)
    db.commit()

    attempted = db.query(Exercise).order_by(Exercise.order_index).limit(3).all()
    attempted_pairs = {e.id: e.slot_key for e in attempted}
    for e in attempted:
        db.add(ExerciseAttempt(user_id=user.id, exercise_id=e.id, lesson_id=lesson.id, is_correct=True, answer="a"))
    db.commit()

    _generate(lesson, _plan_slot_dicts(), question_prefix="Rewritten")

    db.expire_all()
    for attempt in db.query(ExerciseAttempt).all():
        assert attempt.exercise_id in attempted_pairs, "an attempt lost its exercise row across regeneration"
        row = db.query(Exercise).filter(Exercise.id == attempt.exercise_id).one()
        assert row.slot_key == attempted_pairs[attempt.exercise_id], (
            "the attempt's exercise row now answers to a different slot — history has been remapped"
        )
        assert row.question.startswith("Rewritten"), "the row should carry the regenerated content"


# ── 2.22: {slot_key → UUID} stability, extension adds without touching ──────

def test_identity_mapping_is_stable_and_extension_only_adds(workflow_db):
    db, _ = workflow_db
    lesson = _seed_lesson(db)

    _generate(lesson, _plan_slot_dicts(), question_prefix="First")
    snapshot = _mapping(db, lesson)

    _generate(lesson, _plan_slot_dicts(), question_prefix="Second")
    db.expire_all()
    assert _mapping(db, lesson) == snapshot, (
        "a surviving slot_key maps to a different UUID — persistence has quietly "
        "reverted to replace-mode. Stage 1 keeps the attempts alive, but they "
        "have silently detached from their exercises; no other test notices this."
    )

    # Re-plan with one extra slot: only the new key may mint a new UUID.
    _generate(lesson, _plan_slot_dicts(target_count=11), question_prefix="Extended")
    db.expire_all()
    extended = _mapping(db, lesson)
    new_keys = set(extended) - set(snapshot)
    assert new_keys == {"mcq.std.10"}, "extending the plan must add exactly the new slot"
    assert {k: v for k, v in extended.items() if k in snapshot} == snapshot, (
        "extending the plan touched a pre-existing (slot_key, UUID) pair"
    )
