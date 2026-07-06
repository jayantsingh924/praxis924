# Praxis924 — structured lesson generation pipeline.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Flow (triggered when an admin clicks "Generate"):
#   1. Load lesson (name, topic) + its YAML source from the DB.
#   2. Generate 4 sections via the LLM.
#   3. AI review loop per section: score; if < THRESHOLD, improve & regenerate
#      (up to MAX_IMPROVE_ROUNDS extra rounds).
#   4. Generate exercises (MCQ, fill-in-the-blank, calculation).
#   5. Persist sections + exercises; set generation_status = generated.

import json
import logging
from uuid import UUID

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.utils import slugify
from app.models.content import (
    ContentItem, Framework, Technology, LessonSection, Exercise,
    SectionType, ExerciseType, GenerationStatus, LessonLevel, ContentStatus,
)
from app.repositories.content_repository import content_repository
from app.services.llm_service import llm_service
from app.services.datasource_service import retrieve, framework_has_data
from app.core.exceptions import ResourceNotFoundError

logger = logging.getLogger("Praxis924.Generation")

MAX_SYLLABUS_LESSONS = 30
_VALID_LEVELS = {l.value for l in LessonLevel}

SCORE_THRESHOLD = 7
MAX_IMPROVE_ROUNDS = 2
# Cap the source text sent to the LLM so large uploads don't blow the request
# size (HF returns HTTP 413). The full source stays in the DB.
# Grounded source is sent in every section/exercise prompt, so keep it small to stay
# within provider tokens-per-minute limits (e.g. Groq free tier = 12k TPM).
MAX_SOURCE_CHARS = 3000

# Section type -> (human label, author instructions)
SECTION_PLAN = [
    (SectionType.main_explanation, "Main Explanation",
     "Explain the concept thoroughly from basics to advanced, with definitions and reasoning."),
    (SectionType.practical_explanation, "Practical Example",
     "Give a concrete, real-world practical example with a runnable code snippet and walkthrough."),
    (SectionType.key_principles, "Key Points / Rules / Principles",
     "List the key points, rules, and principles as concise, memorable bullet points."),
    (SectionType.summary, "Summary",
     "Summarize the lesson in a short, clear recap a learner can revise quickly."),
]

# Exercise kind -> (human label, count)
EXERCISE_PLAN = [
    (ExerciseType.mcq, "multiple-choice (MCQ)", 3),
    (ExerciseType.fill_blank, "fill-in-the-blank", 2),
    (ExerciseType.calculation, "calculation problem", 2),
]


class LLMUnavailableError(RuntimeError):
    """Raised when a configured LLM provider fails mid-generation (e.g. HF quota/402,
    network) so the lesson is marked failed and stays re-runnable — rather than being
    silently persisted with placeholder content."""


def _generate_one_section(section_type, label, instructions, *, title, topic, source):
    """Generate a section and run the AI review/improve loop. Returns (content, score, rounds)."""
    content = llm_service.generate_section(
        section_label=label, instructions=instructions, title=title, topic=topic, source=source
    )
    if content is None:
        raise LLMUnavailableError(
            f"LLM unavailable while generating the '{label}' section "
            "(Hugging Face quota/network). Lesson left re-runnable."
        )
    score = llm_service.score_section(section_label=label, content=content)
    rounds = 0
    while score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS:
        rounds += 1
        logger.info("Section '%s' scored %s (<%s); improvement round %s", label, score, SCORE_THRESHOLD, rounds)
        content = llm_service.improve_section(
            section_label=label, content=content, source=source, score=score
        )
        score = llm_service.score_section(section_label=label, content=content)
    return content, score, rounds


def _build_source(db: Session, lesson) -> str:
    """Build the grounded source for a lesson: retrieved dataset chunks when the
    framework has data, else the lesson's raw_content. Capped at MAX_SOURCE_CHARS."""
    source = ""
    if framework_has_data(db, lesson.framework_id):
        query = f"{lesson.title} {lesson.topic or ''}".strip()
        chunks = retrieve(db, lesson.framework_id, query, k=6)
        if chunks:
            source = "\n\n---\n\n".join(chunks)
    if not source:
        source = lesson.raw_content or ""
    return source[:MAX_SOURCE_CHARS]


def generate_lesson(content_id: UUID) -> None:
    """Run the full generation pipeline for a lesson. Designed to run in a background task
    with its own DB session."""
    db = SessionLocal()
    try:
        lesson = db.query(ContentItem).filter(ContentItem.id == content_id).first()
        if not lesson:
            logger.warning("generate_lesson: lesson %s not found", content_id)
            return

        lesson.generation_status = GenerationStatus.generating
        lesson.generation_error = None
        db.add(lesson)
        db.commit()

        title = lesson.title
        topic = lesson.topic or ""

        # Ground the source in the framework's linked dataset when available.
        source = _build_source(db, lesson)

        # Clear any previous generation output (regeneration).
        db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).delete()
        db.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
        db.commit()

        # 3 + 4. Generate sections with the review loop.
        for order, (section_type, label, instructions) in enumerate(SECTION_PLAN):
            content, score, rounds = _generate_one_section(
                section_type, label, instructions, title=title, topic=topic, source=source
            )
            db.add(LessonSection(
                lesson_id=lesson.id,
                section_type=section_type,
                content=content,
                score=score,
                rounds=rounds,
                order_index=order,
            ))
        db.commit()

        # 5. Generate exercises.
        order = 0
        for kind, label, count in EXERCISE_PLAN:
            items = llm_service.generate_exercises(
                kind=kind.value, kind_label=label, title=title, topic=topic, source=source, count=count
            )
            if items is None:  # provider configured but failed — don't persist junk
                raise LLMUnavailableError(f"LLM unavailable generating {label} exercises")
            for item in items:
                if not isinstance(item, dict):
                    continue
                options = item.get("options")
                options_str = json.dumps(options) if isinstance(options, list) and options else None
                db.add(Exercise(
                    lesson_id=lesson.id,
                    exercise_type=kind,
                    question=str(item.get("question", "")).strip() or "Untitled question",
                    options=options_str,
                    answer=(str(item["answer"]) if item.get("answer") is not None else None),
                    solution=(str(item["solution"]) if item.get("solution") is not None else None),
                    order_index=order,
                ))
                order += 1
        db.commit()

        # 6. Mark generated.
        lesson.generation_status = GenerationStatus.generated
        lesson.version = (lesson.version or 1) + 1
        db.add(lesson)
        db.commit()
        logger.info("Lesson %s generated: %s sections, %s exercises", content_id, len(SECTION_PLAN), order)

    except Exception as exc:  # noqa: BLE001 - record failure, never crash the worker
        logger.exception("Lesson generation failed for %s: %s", content_id, exc)
        try:
            # The session may be in a pending-rollback state if the failure was a
            # flush/commit error — clear it or the recovery query below throws too.
            db.rollback()
            lesson = db.query(ContentItem).filter(ContentItem.id == content_id).first()
            if lesson:
                lesson.generation_status = GenerationStatus.failed
                lesson.generation_error = str(exc)[:1000]
                db.add(lesson)
                db.commit()
        except Exception:
            db.rollback()
    finally:
        db.close()


def fill_lesson_gaps(db: Session, content_id: UUID) -> dict:
    """Token-frugal regenerate: generate ONLY the parts that are missing or empty —
    absent/blank sections and exercise kinds with zero items. Existing, non-empty
    content is left untouched. Makes ZERO LLM calls when the lesson is already complete.

    Returns a summary: {filled, sections_added, exercises_added, skipped, message}.
    """
    lesson = db.query(ContentItem).filter(ContentItem.id == content_id).first()
    if not lesson:
        raise ResourceNotFoundError("Content item not found")

    by_type = {}
    for s in lesson.sections:
        by_type.setdefault(s.section_type, s)

    # A section is a "gap" if it's absent OR its content is blank/whitespace.
    missing_sections = [
        (order, stype, label, instr)
        for order, (stype, label, instr) in enumerate(SECTION_PLAN)
        if not (by_type.get(stype) and (by_type[stype].content or "").strip())
    ]

    ex_counts = {}
    for e in lesson.exercises:
        ex_counts[e.exercise_type] = ex_counts.get(e.exercise_type, 0) + 1
    missing_ex = [(k, l, c) for (k, l, c) in EXERCISE_PLAN if ex_counts.get(k, 0) == 0]

    kept = [label for (stype, label, _instr) in SECTION_PLAN
            if by_type.get(stype) and (by_type[stype].content or "").strip()]

    # Nothing missing -> no LLM calls at all.
    if not missing_sections and not missing_ex:
        return {
            "filled": False, "sections_added": [], "exercises_added": 0, "skipped": kept,
            "message": "Lesson already complete — nothing to regenerate (0 tokens used).",
        }

    source = _build_source(db, lesson)
    title, topic = lesson.title, lesson.topic or ""

    sections_added = []
    for order, stype, label, instr in missing_sections:
        content, score, rounds = _generate_one_section(
            stype, label, instr, title=title, topic=topic, source=source
        )
        existing = by_type.get(stype)
        if existing:
            existing.content, existing.score, existing.rounds = content, score, rounds
            db.add(existing)
        else:
            db.add(LessonSection(
                lesson_id=lesson.id, section_type=stype, content=content,
                score=score, rounds=rounds, order_index=order,
            ))
        sections_added.append(label)
    db.commit()

    exercises_added = 0
    next_order = len(lesson.exercises)
    for kind, label, count in missing_ex:
        # None => provider configured but the call failed; skip this kind rather
        # than crash — the admin can re-run fill-gaps when the provider recovers.
        for item in (llm_service.generate_exercises(
            kind=kind.value, kind_label=label, title=title, topic=topic, source=source, count=count
        ) or []):
            if not isinstance(item, dict):
                continue
            # Skip dev/quota-fallback placeholders so an outage never injects junk exercises.
            q, sol = str(item.get("question") or ""), str(item.get("solution") or "")
            if sol.startswith("Configure HF_TOKEN") or q.startswith(f"[{title}]"):
                continue
            options = item.get("options")
            db.add(Exercise(
                lesson_id=lesson.id, exercise_type=kind,
                question=str(item.get("question", "")).strip() or "Untitled question",
                options=json.dumps(options) if isinstance(options, list) and options else None,
                answer=(str(item["answer"]) if item.get("answer") is not None else None),
                solution=(str(item["solution"]) if item.get("solution") is not None else None),
                order_index=next_order + exercises_added,
            ))
            exercises_added += 1
    db.commit()

    # The lesson now has content — mark it generated (clears a prior failed/pending state).
    if lesson.generation_status != GenerationStatus.generated:
        lesson.generation_status = GenerationStatus.generated
        lesson.generation_error = None
        db.add(lesson)
        db.commit()

    return {
        "filled": True, "sections_added": sections_added, "exercises_added": exercises_added,
        "skipped": kept,
        "message": f"Filled {len(sections_added)} section(s) and added {exercises_added} exercise(s); "
                   f"kept {len(kept)} existing section(s).",
    }


def create_syllabus(db: Session, framework: Framework, subject: str, notes: str = "") -> list:
    """Generate an ordered course outline and create lesson drafts under the framework.
    Synchronous (one LLM call). Returns the created ContentItem rows."""
    tech = db.query(Technology).filter(Technology.id == framework.technology_id).first()
    outline = llm_service.generate_syllabus(
        subject=subject, technology=tech.name if tech else "", framework=framework.name, notes=notes,
    )

    created = []
    for idx, item in enumerate(outline[:MAX_SYLLABUS_LESSONS]):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        topic = str(item.get("topic", "") or subject).strip()
        level = str(item.get("level", "basic")).strip().lower()
        if level not in _VALID_LEVELS:
            level = "basic"
        seed = (
            f"subject: {subject}\nframework: {framework.name}\n"
            f"lesson: {title}\ntopic: {topic}\nlevel: {level}"
        )
        lesson = content_repository.create_content(
            db,
            framework_id=framework.id,
            data={
                "title": title,
                "slug": None,
                "topic": topic,
                "level": LessonLevel(level),
                "order_index": idx,
                "content_format": "text",
                "raw_content": seed,
                "status": ContentStatus.draft,
                "generation_status": GenerationStatus.pending,
            },
        )
        created.append(lesson)

    logger.info("Syllabus created for framework %s: %s lessons", framework.id, len(created))
    return created


def generate_all_pending(framework_id: UUID) -> None:
    """Background task: generate content for every not-yet-generated lesson in a
    framework, one at a time (respects LLM rate limits)."""
    db = SessionLocal()
    try:
        lessons = (
            db.query(ContentItem)
            .filter(
                ContentItem.framework_id == framework_id,
                ContentItem.generation_status.in_([GenerationStatus.pending, GenerationStatus.failed]),
            )
            .order_by(ContentItem.order_index)
            .all()
        )
        ids = [l.id for l in lessons]
    finally:
        db.close()

    logger.info("Bulk-generating %s lesson(s) for framework %s", len(ids), framework_id)
    for cid in ids:
        generate_lesson(cid)  # each opens its own session; sequential
