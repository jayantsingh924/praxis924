# Praxis924 — P0 1.3: an LLM/provider outage mid-generation leaves the lesson re-runnable.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# CLAUDE.md's own claim: "Raises LLMUnavailableError (leaves lesson re-runnable) when the
# provider is down/quota'd." Before this file, ZERO tests anywhere referenced
# `LLMUnavailableError` — this was a real P0 coverage gap (found during the content-generation
# test-plan execution, 2026-08-14), not merely an untested corner.
#
# Same technique as test_exercise_regeneration_regression.py: `generate_lesson_workflow` and its
# `@DBOS.step()` children are plain callables outside an active DBOS workflow context, driven
# directly against an isolated SQLite engine with `generation_workflow.SessionLocal` monkeypatched
# to it — no DBOS launch, no live Postgres, no LLM/provider cost.

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.security import get_password_hash
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Framework, GenerationRun, GenerationRunStatus, GenerationStatus, LessonLevel, LessonSection, Technology
from app.domains.identity.models.user import ExperienceLevel, User, UserRole
from app.domains.curriculum.workflows import generation_workflow as gw
from app.domains.curriculum.services.content_generation import LLMUnavailableError


@pytest.fixture
def workflow_db(monkeypatch):
    """Isolated engine + the workflow module's SessionLocal pointed at it (same pattern as
    test_exercise_regeneration_regression.py's `workflow_db` fixture)."""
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


def _seed_lesson(db) -> ContentItem:
    sfx = uuid.uuid4().hex[:8]
    tech = Technology(name="Outage", slug=f"outage-tech-{sfx}")
    db.add(tech)
    db.flush()
    dom = Domain(technology_id=tech.id, name="OutageD", slug=f"outage-dom-{sfx}", kind="core")
    db.add(dom)
    db.flush()
    fw = Framework(domain_id=dom.id, name="OutageP", slug=f"outage-path-{sfx}", order_index=0)
    db.add(fw)
    db.commit()
    lesson = ContentItem(
        framework_id=fw.id, title="Outage lesson", slug=f"outage-lesson-{sfx}", topic="t",
        level=LessonLevel.basic, order_index=0, content_format="text",
        raw_content="objective: survive a provider outage",
        status=ContentStatus.draft, generation_status=GenerationStatus.pending,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def _enqueue_run_row(db, lesson, attempt=1) -> GenerationRun:
    """Mirrors what `_enqueue_run` (generation_workflow.py) does to the DB, minus the actual
    `generation_queue.enqueue(...)` call — that part needs a launched DBOS runtime and is
    exercised separately by the live-stack integration tests (test_generation_integration.py).
    This is the DB-state half of "enqueue", which is what "re-runnable" is actually about."""
    run = GenerationRun(
        lesson_id=lesson.id, framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued, kind="generate", attempt=attempt,
        review_status="skipped",
    )
    db.add(run)
    lesson.generation_status = GenerationStatus.generating
    lesson.generation_error = None
    db.add(lesson)
    db.commit()
    db.refresh(run)
    return run


def _call_workflow(lesson, run, **kw):
    """Calls the REAL workflow body directly via `__wrapped__` — bypassing DBOS's
    workflow-context machinery (which requires a launched DBOS runtime to checkpoint,
    per `test_exercise_regeneration_regression.py`'s note that steps are "plain callables
    OUTSIDE a workflow" — the parent `@DBOS.workflow()` wrapper itself is not, so calling the
    decorated function directly raises `DBOSException: System database accessed before DBOS
    was launched` even though nothing about the ACTUAL generation logic needs a live DBOS
    system database in this SQLite-backed test). `__wrapped__` is the plain function
    `functools.wraps` preserves — the real code path, minus DBOS's own checkpointing layer,
    which live-stack integration tests already cover (test_generation_integration.py)."""
    return gw.generate_lesson_workflow.__wrapped__(str(lesson.id), str(run.id), **kw)


def _run_workflow_expecting_failure(lesson, run):
    """Calls the REAL workflow function directly; asserts it re-raises (the same behavior
    DBOS needs to see to mark the durable workflow failed)."""
    with pytest.raises(LLMUnavailableError):
        _call_workflow(lesson, run, run_review=False)


# ── 1. Generation fails with LLMUnavailableError ────────────────────────────────────────────

def test_provider_outage_during_section_generation_raises_llm_unavailable(workflow_db, monkeypatch):
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)

    def _boom(*a, **kw):
        raise LLMUnavailableError("simulated provider outage")
    monkeypatch.setattr(gw, "_gen_section_step", _boom)

    _run_workflow_expecting_failure(lesson, run)


# ── 2. The failed attempt is recorded correctly ─────────────────────────────────────────────

def test_failed_run_is_recorded_with_status_and_error(workflow_db, monkeypatch):
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)
    monkeypatch.setattr(
        gw, "_gen_section_step",
        lambda *a, **kw: (_ for _ in ()).throw(LLMUnavailableError("simulated provider outage")),
    )

    _run_workflow_expecting_failure(lesson, run)

    db.refresh(run)
    assert run.status == GenerationRunStatus.failed
    assert run.error and "simulated provider outage" in run.error
    assert run.finished_at is not None


# ── 3. The lesson stays safely re-runnable (never stuck at "generating") ───────────────────

def test_lesson_status_moves_to_failed_not_stuck_generating(workflow_db, monkeypatch):
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)
    assert lesson.generation_status == GenerationStatus.generating  # the enqueue-time state

    monkeypatch.setattr(
        gw, "_gen_section_step",
        lambda *a, **kw: (_ for _ in ()).throw(LLMUnavailableError("simulated provider outage")),
    )
    _run_workflow_expecting_failure(lesson, run)

    db.refresh(lesson)
    assert lesson.generation_status == GenerationStatus.failed, (
        "a lesson must never be left stuck at 'generating' after a provider outage — that "
        "would permanently block every future generate/regenerate attempt via the atomic "
        "claim guard (`generation_status != generating`)"
    )
    assert lesson.generation_error and "simulated provider outage" in lesson.generation_error

    # The actual "re-runnable" mechanism: the atomic claim used by both the single-lesson and
    # batch generate routes only refuses `generating` — `failed` must pass it.
    reclaimable = lesson.generation_status != GenerationStatus.generating
    assert reclaimable


# ── 4. A subsequent successful generation completes normally ───────────────────────────────

def test_a_second_attempt_after_failure_completes_successfully(workflow_db, monkeypatch):
    db = workflow_db
    lesson = _seed_lesson(db)

    # Attempt 1: fails.
    run1 = _enqueue_run_row(db, lesson, attempt=1)
    monkeypatch.setattr(
        gw, "_gen_section_step",
        lambda *a, **kw: (_ for _ in ()).throw(LLMUnavailableError("simulated provider outage")),
    )
    _run_workflow_expecting_failure(lesson, run1)
    db.refresh(lesson)
    assert lesson.generation_status == GenerationStatus.failed

    # Attempt 2: the outage clears. Re-enqueue (mirrors what the generate endpoint does on
    # retry) and let the real steps run — stub only the section/exercise CONTENT generation
    # (the actual LLM call), not the persistence/orchestration logic being tested.
    run2 = _enqueue_run_row(db, lesson, attempt=2)
    monkeypatch.setattr(
        gw, "_gen_section_step",
        lambda label, instructions, title, topic, source, level, previously_written,
               exclusions, pinned_version, section_evidence,
               existing_visuals=None: f"Generated content for {label}.",
    )
    monkeypatch.setattr(gw, "_score_section_step", lambda *a, **kw: 10)  # skip the improve loop
    monkeypatch.setattr(gw, "_plan_exercises_step", lambda *a, **kw: [])  # no exercises needed
    monkeypatch.setattr(gw, "_gen_and_persist_glossary_step", lambda *a, **kw: None)
    monkeypatch.setattr(gw, "_review_exercises_step", lambda slot_results, **kw: slot_results)

    _call_workflow(lesson, run2, run_review=False)

    db.refresh(lesson)
    db.refresh(run2)
    assert lesson.generation_status == GenerationStatus.generated
    assert run2.status == GenerationRunStatus.generated
    sections = db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).all()
    assert len(sections) == 4
    assert all(s.content.startswith("Generated content for") for s in sections)


# ── 5. No partial generation corrupts or publishes learner-visible content ─────────────────

def test_failed_generation_leaves_no_partial_sections_behind(workflow_db, monkeypatch):
    """The workflow only calls `_persist_sections_step` AFTER all 4 sections are generated
    (see the loop in `generate_lesson_workflow`) — an outage on section 2 of 4 must leave
    ZERO sections persisted, not 1, because a half-written lesson is worse than an
    unstarted one: it would look plausible in the admin list while being incomplete."""
    db = workflow_db
    lesson = _seed_lesson(db)
    run = _enqueue_run_row(db, lesson)

    calls = {"n": 0}
    def _fail_on_second_section(label, instructions, title, topic, source, level,
                                 previously_written, exclusions, pinned_version, section_evidence,
                                 existing_visuals=None):
        calls["n"] += 1
        if calls["n"] == 2:
            raise LLMUnavailableError("simulated outage mid-lesson")
        return f"Generated content for {label}."
    monkeypatch.setattr(gw, "_gen_section_step", _fail_on_second_section)
    monkeypatch.setattr(gw, "_score_section_step", lambda *a, **kw: 10)

    _run_workflow_expecting_failure(lesson, run)

    sections = db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).all()
    assert sections == [], (
        "a failed run must not leave any sections persisted — _persist_sections_step is only "
        "called after the full section loop completes, so a mid-loop failure must leave zero "
        "rows, never a partial set"
    )
    db.refresh(lesson)
    assert lesson.status == ContentStatus.draft  # never silently touched status/publication
    assert lesson.generation_status == GenerationStatus.failed
