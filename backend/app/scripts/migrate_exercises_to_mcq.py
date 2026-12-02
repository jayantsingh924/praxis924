# Praxis924 — one-off data migration: make already-generated lessons MCQ-only, min 10 exercises.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Generation now only produces MCQ exercises (see exercise_planner.validate_metadata), but lessons
# generated before that change still carry a mix of mcq/fill_blank/calculation and only ~6 total.
# This script, for every already-generated lesson: drops its fill_blank/calculation exercises, then
# backfills MCQ exercises (grounded in the lesson's own section content) up to a minimum of 10.
#
# Per-lesson failures (LLM unavailable/quota) are logged and skipped, not fatal to the batch.
# Run inside the backend container:
#     docker compose exec backend python -m app.scripts.migrate_exercises_to_mcq

import json
import logging

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Exercise, ExerciseType, GenerationStatus
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.services.content_generation import MAX_SOURCE_CHARS, is_valid_exercise_item

logger = logging.getLogger("Praxis924.Migration")
logging.basicConfig(level=logging.INFO)

MIN_EXERCISES = 10


def _lesson_content(lesson) -> str:
    texts = [f"### {s.section_type.value}\n{s.content}" for s in lesson.sections if (s.content or "").strip()]
    return "\n\n".join(texts)[:MAX_SOURCE_CHARS]


def migrate_lesson(db, lesson) -> str:
    non_mcq = [e for e in lesson.exercises if e.exercise_type != ExerciseType.mcq]
    for e in non_mcq:
        db.delete(e)
    if non_mcq:
        db.commit()

    remaining = [e for e in lesson.exercises if e.exercise_type == ExerciseType.mcq]
    missing = MIN_EXERCISES - len(remaining)
    if missing <= 0:
        return f"'{lesson.title}': dropped {len(non_mcq)} non-mcq, already had {len(remaining)} mcq"

    lesson_content = _lesson_content(lesson)
    order = max((e.order_index for e in remaining), default=-1) + 1
    items = llm_service.generate_exercises(
        kind=ExerciseType.mcq.value, kind_label="multiple-choice (MCQ)",
        title=lesson.title, topic=lesson.topic or "", source=lesson_content,
        count=missing, lesson_content=lesson_content,
    )
    if items is None:
        return f"'{lesson.title}': dropped {len(non_mcq)} non-mcq, but LLM unavailable — still short {missing}"

    added = 0
    for item in items:
        if not is_valid_exercise_item(ExerciseType.mcq.value, item):
            continue
        options = item.get("options")
        options_str = json.dumps(options) if isinstance(options, list) and options else None
        db.add(Exercise(
            lesson_id=lesson.id,
            exercise_type=ExerciseType.mcq,
            question=str(item.get("question", "")).strip() or "Untitled question",
            options=options_str,
            answer=(str(item["answer"]) if item.get("answer") is not None else None),
            solution=(str(item["solution"]) if item.get("solution") is not None else None),
            order_index=order,
        ))
        order += 1
        added += 1
    db.commit()
    return f"'{lesson.title}': dropped {len(non_mcq)} non-mcq, backfilled {added}/{missing} mcq"


def main():
    db = SessionLocal()
    processed, failed = 0, 0
    try:
        lessons = db.query(ContentItem).filter(
            ContentItem.generation_status == GenerationStatus.generated,
            ContentItem.deleted_at.is_(None),
        ).all()
        logger.info("Migrating exercises for %s generated lessons", len(lessons))
        for lesson in lessons:
            try:
                logger.info(migrate_lesson(db, lesson))
                processed += 1
            except Exception:
                db.rollback()
                logger.exception("Failed migrating exercises for lesson %s ('%s')", lesson.id, lesson.title)
                failed += 1
        logger.info("Done. processed=%s failed=%s", processed, failed)
    finally:
        db.close()


if __name__ == "__main__":
    main()
