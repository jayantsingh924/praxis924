# Praxis924 — durable lesson-generation pipeline (DBOS workflow).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# The whole generation pipeline runs as a DBOS durable workflow:
#   - Each LLM call and DB write is a @DBOS.step (checkpointed to Postgres).
#   - If the process crashes/restarts mid-run, DBOS.launch() resumes the workflow
#     from the last completed step — no orphaned "generating" lessons.
#   - A GenerationRun row tracks the lifecycle (queued -> generating -> generated/failed)
#     for admin/learner visibility, correlated to the DBOS workflow id.

import json
import logging
from datetime import datetime
from uuid import UUID

from dbos import DBOS, Queue, SetWorkflowID

from app.core.dbos_instance import dbos  # noqa: F401 - ensures the DBOS singleton is constructed
from app.core.database import SessionLocal
from app.models.content import (
    ContentItem, LessonSection, Exercise, GenerationRun, LessonCitation,
    SectionType, ExerciseType, GenerationStatus, GenerationRunStatus,
)
from app.services.llm_service import llm_service
from app.services.datasource_service import retrieve_chunks, framework_has_data
from app.services.content_generation import (
    SECTION_PLAN, EXERCISE_PLAN, SCORE_THRESHOLD, MAX_IMPROVE_ROUNDS,
    MAX_SOURCE_CHARS, LLMUnavailableError,
)

logger = logging.getLogger("Praxis924.Generation")

# Concurrency is configured at launch time; default 1 keeps LLM rate-limit pressure low.
from app.core.config import settings
generation_queue = Queue("lesson_generation", concurrency=max(1, settings.GENERATION_CONCURRENCY))


# ============================== Steps ==============================
@DBOS.step()
def _start_run_step(content_id: str, run_id: str) -> None:
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.status: GenerationRunStatus.generating, GenerationRun.started_at: now}
        )
        db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).update(
            {ContentItem.generation_status: GenerationStatus.generating, ContentItem.generation_error: None}
        )
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _ground_source_step(content_id: str, run_id: str) -> dict:
    """Load the lesson, assemble grounded source material from the framework's dataset,
    and persist the retrieved chunks as LessonCitation rows (source references).

    Idempotent: citations for the lesson are replaced wholesale, so a regenerated or
    crash-recovered run leaves exactly one set of citations.
    """
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if not lesson:
            raise ValueError(f"Lesson {content_id} not found")
        title = lesson.title
        topic = lesson.topic or ""
        lid = lesson.id
        source = ""
        retrieved = []
        if framework_has_data(db, lesson.framework_id):
            query = f"{title} {topic}".strip()
            retrieved = retrieve_chunks(db, lesson.framework_id, query, k=6)
            if retrieved:
                source = "\n\n---\n\n".join(item["chunk"].text for item in retrieved)
                logger.info("Lesson %s grounded with %s retrieved chunks", content_id, len(retrieved))
        if not source:
            source = lesson.raw_content or ""
        source = source[:MAX_SOURCE_CHARS]

        # Replace this lesson's citations with the chunks that grounded this run.
        db.query(LessonCitation).filter(LessonCitation.lesson_id == lid).delete()
        for order, item in enumerate(retrieved):
            chunk = item["chunk"]
            source_name = chunk.data_source.name if chunk.data_source else None
            db.add(LessonCitation(
                lesson_id=lid,
                run_id=UUID(run_id),
                chunk_id=chunk.id,
                data_source_id=chunk.data_source_id,
                source_name=source_name,
                snippet=chunk.text,
                score=item.get("score"),
                method=item.get("method", "fallback"),
                order_index=order,
            ))
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.chunks_used: len(retrieved)}
        )
        db.commit()
        return {"title": title, "topic": topic, "source": source}
    finally:
        db.close()


@DBOS.step(retries_allowed=False)
def _gen_section_step(label: str, instructions: str, title: str, topic: str, source: str) -> str:
    content = llm_service.generate_section(
        section_label=label, instructions=instructions, title=title, topic=topic, source=source
    )
    if content is None:
        raise LLMUnavailableError(f"LLM unavailable generating section '{label}'")
    return content


@DBOS.step(retries_allowed=False)
def _score_section_step(label: str, content: str) -> int:
    return llm_service.score_section(section_label=label, content=content)


@DBOS.step(retries_allowed=False)
def _improve_section_step(label: str, content: str, source: str, score: int) -> str:
    return llm_service.improve_section(section_label=label, content=content, source=source, score=score)


@DBOS.step(retries_allowed=False)
def _gen_exercises_step(kind: str, kind_label: str, title: str, topic: str, source: str, count: int) -> list:
    items = llm_service.generate_exercises(
        kind=kind, kind_label=kind_label, title=title, topic=topic, source=source, count=count
    )
    if items is None:
        # Provider configured but call failed / output unparseable — fail the run
        # (leaves the lesson re-runnable) instead of persisting placeholder junk.
        raise LLMUnavailableError(f"LLM unavailable generating {kind_label} exercises")
    return items


@DBOS.step()
def _persist_sections_step(content_id: str, sections: list) -> None:
    """Idempotent: replace any existing sections for this lesson."""
    db = SessionLocal()
    try:
        lid = UUID(content_id)
        db.query(LessonSection).filter(LessonSection.lesson_id == lid).delete()
        for s in sections:
            db.add(LessonSection(
                lesson_id=lid,
                section_type=SectionType(s["section_type"]),
                content=s["content"],
                score=s["score"],
                rounds=s["rounds"],
                order_index=s["order_index"],
            ))
        db.commit()
    finally:
        db.close()


@DBOS.step()
def _persist_exercises_step(content_id: str, exercises: list) -> int:
    """Idempotent: replace any existing exercises for this lesson. Returns the count."""
    db = SessionLocal()
    try:
        lid = UUID(content_id)
        db.query(Exercise).filter(Exercise.lesson_id == lid).delete()
        order = 0
        for kind, items in exercises:
            for item in items:
                if not isinstance(item, dict):
                    continue
                options = item.get("options")
                options_str = json.dumps(options) if isinstance(options, list) and options else None
                db.add(Exercise(
                    lesson_id=lid,
                    exercise_type=ExerciseType(kind),
                    question=str(item.get("question", "")).strip() or "Untitled question",
                    options=options_str,
                    answer=(str(item["answer"]) if item.get("answer") is not None else None),
                    solution=(str(item["solution"]) if item.get("solution") is not None else None),
                    order_index=order,
                ))
                order += 1
        db.commit()
        return order
    finally:
        db.close()


@DBOS.step()
def _finish_run_step(content_id: str, run_id: str, section_count: int, exercise_count: int) -> None:
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        lesson = db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).first()
        if lesson:
            lesson.generation_status = GenerationStatus.generated
            lesson.version = (lesson.version or 1) + 1
            db.add(lesson)
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.status: GenerationRunStatus.generated, GenerationRun.finished_at: now}
        )
        db.commit()
        logger.info("Lesson %s generated: %s sections, %s exercises", content_id, section_count, exercise_count)
    finally:
        db.close()


@DBOS.step()
def _fail_run_step(content_id: str, run_id: str, error: str) -> None:
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        db.query(ContentItem).filter(ContentItem.id == UUID(content_id)).update(
            {ContentItem.generation_status: GenerationStatus.failed, ContentItem.generation_error: error[:1000]}
        )
        db.query(GenerationRun).filter(GenerationRun.id == UUID(run_id)).update(
            {GenerationRun.status: GenerationRunStatus.failed, GenerationRun.finished_at: now, GenerationRun.error: error[:1000]}
        )
        db.commit()
    finally:
        db.close()


# ============================== Workflow ==============================
@DBOS.workflow()
def generate_lesson_workflow(content_id: str, run_id: str) -> None:
    """Durable end-to-end generation. Each step is checkpointed; on restart the
    workflow resumes from the last completed step."""
    try:
        _start_run_step(content_id, run_id)
        ctx = _ground_source_step(content_id, run_id)
        title, topic, source = ctx["title"], ctx["topic"], ctx["source"]

        sections = []
        for order, (section_type, label, instructions) in enumerate(SECTION_PLAN):
            content = _gen_section_step(label, instructions, title, topic, source)
            score = _score_section_step(label, content)
            rounds = 0
            while score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS:
                rounds += 1
                content = _improve_section_step(label, content, source, score)
                score = _score_section_step(label, content)
            sections.append({
                "section_type": section_type.value,
                "content": content,
                "score": score,
                "rounds": rounds,
                "order_index": order,
            })
        _persist_sections_step(content_id, sections)

        exercises = []
        for kind, kind_label, count in EXERCISE_PLAN:
            items = _gen_exercises_step(kind.value, kind_label, title, topic, source, count)
            exercises.append((kind.value, items))
        exercise_count = _persist_exercises_step(content_id, exercises)

        _finish_run_step(content_id, run_id, len(sections), exercise_count)
    except Exception as exc:  # noqa: BLE001 - record failure, then surface to DBOS
        logger.exception("Lesson generation failed for %s: %s", content_id, exc)
        _fail_run_step(content_id, run_id, str(exc))
        raise


# ============================== Enqueue helpers ==============================
def enqueue_lesson_generation(db, lesson) -> GenerationRun:
    """Create a queued GenerationRun and durably enqueue its workflow. The DBOS
    workflow id is set equal to the run id for clean correlation + idempotency."""
    attempt = (
        db.query(GenerationRun).filter(GenerationRun.lesson_id == lesson.id).count() + 1
    )
    run = GenerationRun(
        lesson_id=lesson.id,
        framework_id=lesson.framework_id,
        status=GenerationRunStatus.queued,
        attempt=attempt,
    )
    db.add(run)
    # Mirror the queued state on the lesson so existing UI/polling reflects it.
    lesson.generation_status = GenerationStatus.generating
    lesson.generation_error = None
    db.add(lesson)
    db.commit()
    db.refresh(run)

    run_id = str(run.id)
    try:
        with SetWorkflowID(run_id):
            generation_queue.enqueue(generate_lesson_workflow, str(lesson.id), run_id)
    except Exception as exc:
        # Enqueue failed (DBOS not launched / DB hiccup): without this rollback the
        # lesson stays "generating" forever with no workflow, and the status guard
        # on the generate endpoints blocks every retry.
        db.rollback()
        lesson.generation_status = GenerationStatus.failed
        lesson.generation_error = f"Could not enqueue generation: {exc}"[:1000]
        run.status = GenerationRunStatus.failed
        run.error = str(exc)[:1000]
        db.add(lesson)
        db.add(run)
        db.commit()
        raise

    run.workflow_id = run_id
    db.add(run)
    db.commit()
    db.refresh(run)
    return run
