# Praxis924 — admin-driven learner-language (Hindi) translation workflow.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Phase 3: Generate -> Draft -> Admin review/edit -> Publish.

AI-generated Hindi is NEVER auto-published (owner ruling, Phase 3 brief):
`generate_translation_draft` always leaves rows in `status="draft"`; only
`publish_translation` flips them live, and only for rows whose
`source_version` matches the lesson's CURRENT `ContentItem.version` — a draft
translated against an older English version is BLOCKED from publishing until
regenerated, so a translation can never go live already-known-stale.

Regenerating a language that already has a PUBLISHED row takes it OFFLINE
(the lesson silently falls back to English, per content_localization.py's
existing fallback contract) the instant the new draft is written, rather than
overwriting a still-published row's text in place. This mirrors this
project's existing "AI can never overwrite published work" rule for research
citations (see CLAUDE.md), applied here to translations.

`answer` is never asked for, never translated, never touched — see
content_localization.py's `correct_option_index` for why that identity must
stay English-only regardless of language.
"""
import json
from typing import Optional
from uuid import UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.domains.curriculum.models.content import ContentItem, LessonSection, Exercise, LessonSectionTranslation, ExerciseTranslation
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.services.content_generation import LLMUnavailableError, SECTION_PLAN


def _section_label(section) -> str:
    return next(
        (lbl for stype, lbl, _instr in SECTION_PLAN if stype == section.section_type),
        section.section_type.value,
    )


def _upsert_section_translation(db: Session, section_id, language: str, content: str, source_version: int) -> None:
    """Query-then-insert isn't atomic, so two overlapping `generate` calls for
    the SAME lesson (observed in practice: a request whose client had already
    been killed/timed out kept running server-side and committed late,
    colliding with a fresh retry) can both decide "no row exists yet" and then
    race on the INSERT, violating `uq_section_translation_lang` with an
    unhandled 500. Flushing per-row inside a SAVEPOINT lets a lost race be
    detected and converted into the UPDATE it should have been, instead of
    taking down the whole request."""
    row = (
        db.query(LessonSectionTranslation)
        .filter(LessonSectionTranslation.section_id == section_id, LessonSectionTranslation.language == language)
        .first()
    )
    if row:
        row.content = content
        row.status = "draft"  # regenerating a published row takes it offline until re-reviewed
        row.source_version = source_version
        db.add(row)
        db.flush()
        return
    try:
        with db.begin_nested():
            db.add(LessonSectionTranslation(
                section_id=section_id, language=language, content=content,
                status="draft", source_version=source_version,
            ))
            db.flush()
    except IntegrityError:
        # Lost the race — someone else inserted it between our SELECT and our
        # INSERT. Re-fetch and update instead of failing the whole request.
        row = (
            db.query(LessonSectionTranslation)
            .filter(LessonSectionTranslation.section_id == section_id, LessonSectionTranslation.language == language)
            .first()
        )
        row.content = content
        row.status = "draft"
        row.source_version = source_version
        db.add(row)
        db.flush()


def _upsert_exercise_translation(db: Session, exercise_id, language: str, *, question: str,
                                  options: list, solution: str, source_version: int) -> None:
    """Same race-safety as `_upsert_section_translation`, for exercises."""
    row = (
        db.query(ExerciseTranslation)
        .filter(ExerciseTranslation.exercise_id == exercise_id, ExerciseTranslation.language == language)
        .first()
    )
    if row:
        row.question = question
        row.options = json.dumps(options)
        row.solution = solution
        row.status = "draft"
        row.source_version = source_version
        db.add(row)
        db.flush()
        return
    try:
        with db.begin_nested():
            db.add(ExerciseTranslation(
                exercise_id=exercise_id, language=language, question=question,
                options=json.dumps(options), solution=solution,
                status="draft", source_version=source_version,
            ))
            db.flush()
    except IntegrityError:
        row = (
            db.query(ExerciseTranslation)
            .filter(ExerciseTranslation.exercise_id == exercise_id, ExerciseTranslation.language == language)
            .first()
        )
        row.question = question
        row.options = json.dumps(options)
        row.solution = solution
        row.status = "draft"
        row.source_version = source_version
        db.add(row)
        db.flush()


def generate_translation_draft(db: Session, item: ContentItem, language: str) -> dict:
    """Generate (or regenerate) a DRAFT translation for every section and exercise
    of `item`. Never sets status="published" — see module docstring.

    Raises LLMUnavailableError only when NOTHING could be translated (provider
    fully down). A partial failure (some sections/exercises succeed, others
    don't) is reported in the returned dict's `failed` list rather than raised,
    so a flaky provider doesn't discard what DID translate."""
    sections = db.query(LessonSection).filter(LessonSection.lesson_id == item.id).all()
    exercises = db.query(Exercise).filter(Exercise.lesson_id == item.id).all()

    translated_sections = 0
    translated_exercises = 0
    failed: list[str] = []

    for section in sections:
        if not (section.content or "").strip():
            continue
        translated = llm_service.translate_section(
            section_label=_section_label(section), content=section.content,
            title=item.title, topic=item.topic or "", target_language=language,
        )
        if translated is None:
            failed.append(f"section:{section.id}")
            continue
        _upsert_section_translation(db, section.id, language, translated, item.version)
        translated_sections += 1

    for exercise in exercises:
        english_options = json.loads(exercise.options) if exercise.options else []
        translated = llm_service.translate_exercise(
            question=exercise.question, options=english_options, solution=exercise.solution,
            target_language=language,
        )
        if translated is None:
            failed.append(f"exercise:{exercise.id}")
            continue
        new_options = translated.get("options")
        # Option COUNT and order must never drift from English — that IS the
        # exercise's identity (grading is by position; see correct_option_index).
        # A malformed AI response is discarded rather than corrupting it.
        if not isinstance(new_options, list) or len(new_options) != len(english_options):
            failed.append(f"exercise:{exercise.id}")
            continue
        _upsert_exercise_translation(
            db, exercise.id, language,
            question=translated.get("question") or exercise.question,
            options=new_options, solution=translated.get("solution") or exercise.solution,
            source_version=item.version,
        )
        translated_exercises += 1

    if translated_sections == 0 and translated_exercises == 0 and (sections or exercises):
        # Nothing was ever `db.add()`-ed in this branch, so there is nothing to
        # roll back — calling rollback() here would only expire every object
        # already loaded in the session for no reason.
        raise LLMUnavailableError(
            "The AI provider is unavailable (or no provider is configured) — no translation was produced."
        )

    db.commit()
    return {
        "translated_sections": translated_sections,
        "translated_exercises": translated_exercises,
        "failed": failed,
    }


def get_translation_review(db: Session, item: ContentItem, language: str) -> dict:
    """Everything an admin needs to review/edit/publish one language's translation
    of one lesson: every section/exercise alongside its current translation row
    (draft or published, or none yet), each flagged `stale` when its
    `source_version` is behind the lesson's CURRENT version."""
    sections = (
        db.query(LessonSection).filter(LessonSection.lesson_id == item.id)
        .order_by(LessonSection.order_index).all()
    )
    exercises = (
        db.query(Exercise).filter(Exercise.lesson_id == item.id)
        .order_by(Exercise.order_index).all()
    )
    section_rows = {}
    if sections:
        rows = db.query(LessonSectionTranslation).filter(
            LessonSectionTranslation.section_id.in_([s.id for s in sections]),
            LessonSectionTranslation.language == language,
        ).all()
        section_rows = {r.section_id: r for r in rows}

    exercise_rows = {}
    if exercises:
        rows = db.query(ExerciseTranslation).filter(
            ExerciseTranslation.exercise_id.in_([e.id for e in exercises]),
            ExerciseTranslation.language == language,
        ).all()
        exercise_rows = {r.exercise_id: r for r in rows}
    current_version = item.version or 1

    section_out = []
    for s in sections:
        row = section_rows.get(s.id)
        section_out.append({
            "section_id": s.id, "section_type": s.section_type.value,
            "english_content": s.content,
            "translation_id": row.id if row else None,
            "content": row.content if row else None,
            "status": row.status if row else None,
            "source_version": row.source_version if row else None,
            "stale": bool(row and row.source_version < current_version),
        })

    exercise_out = []
    for e in exercises:
        row = exercise_rows.get(e.id)
        exercise_out.append({
            "exercise_id": e.id, "english_question": e.question,
            "english_options": json.loads(e.options) if e.options else [],
            "translation_id": row.id if row else None,
            "question": row.question if row else None,
            "options": json.loads(row.options) if (row and row.options) else None,
            "solution": row.solution if row else None,
            "status": row.status if row else None,
            "source_version": row.source_version if row else None,
            "stale": bool(row and row.source_version < current_version),
        })

    return {
        "language": language, "lesson_version": current_version,
        "sections": section_out, "exercises": exercise_out,
    }


def update_section_translation(db: Session, section_id: UUID, language: str, content: str) -> LessonSectionTranslation:
    """Admin edits a draft translation's text. Always reverts to status="draft" —
    editing a currently-published row must be re-reviewed (via publish_translation)
    before it can go live again; the edit itself never re-publishes it."""
    row = (
        db.query(LessonSectionTranslation)
        .filter(LessonSectionTranslation.section_id == section_id, LessonSectionTranslation.language == language)
        .first()
    )
    if not row:
        raise ResourceNotFoundError("No translation draft exists for this section/language yet — generate one first")
    row.content = content
    row.status = "draft"
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_exercise_translation(
    db: Session, exercise_id: UUID, language: str, *,
    question: Optional[str] = None, options: Optional[list] = None, solution: Optional[str] = None,
) -> ExerciseTranslation:
    """Admin edits a draft exercise translation. `options`, if given, must keep the
    exact count of the English row — that count/order IS the exercise's grading
    identity (correct_option_index). Always reverts to status="draft"."""
    row = (
        db.query(ExerciseTranslation)
        .filter(ExerciseTranslation.exercise_id == exercise_id, ExerciseTranslation.language == language)
        .first()
    )
    if not row:
        raise ResourceNotFoundError("No translation draft exists for this exercise/language yet — generate one first")
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if not exercise:
        raise ResourceNotFoundError("Exercise not found")
    english_options = json.loads(exercise.options) if exercise.options else []
    if options is not None:
        if len(options) != len(english_options):
            raise ValidationError(
                f"Translated options must keep the same count as English ({len(english_options)}), got {len(options)}"
            )
        row.options = json.dumps(options)
    if question is not None:
        row.question = question
    if solution is not None:
        row.solution = solution
    row.status = "draft"
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def publish_translation(db: Session, item: ContentItem, language: str) -> dict:
    """Publish every DRAFT translation row for this lesson/language whose
    `source_version` matches the lesson's CURRENT version. A draft translated
    against an older version is BLOCKED (must be regenerated first) — this is
    what stops a translation from ever going live already known to be stale."""
    current_version = item.version or 1
    published_sections, published_exercises = 0, 0
    blocked_sections: list[str] = []
    blocked_exercises: list[str] = []

    section_rows = (
        db.query(LessonSectionTranslation)
        .join(LessonSection, LessonSectionTranslation.section_id == LessonSection.id)
        .filter(LessonSection.lesson_id == item.id, LessonSectionTranslation.language == language)
        .all()
    )
    for row in section_rows:
        if row.status != "draft":
            continue
        if row.source_version != current_version:
            blocked_sections.append(str(row.section_id))
            continue
        row.status = "published"
        published_sections += 1

    exercise_rows = (
        db.query(ExerciseTranslation)
        .join(Exercise, ExerciseTranslation.exercise_id == Exercise.id)
        .filter(Exercise.lesson_id == item.id, ExerciseTranslation.language == language)
        .all()
    )
    for row in exercise_rows:
        if row.status != "draft":
            continue
        if row.source_version != current_version:
            blocked_exercises.append(str(row.exercise_id))
            continue
        row.status = "published"
        published_exercises += 1

    db.commit()
    return {
        "published_sections": published_sections, "published_exercises": published_exercises,
        "blocked_sections": blocked_sections, "blocked_exercises": blocked_exercises,
    }
