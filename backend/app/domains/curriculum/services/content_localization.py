# Praxis924 — learner-language content overlay.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Applies a learner's language preference to already-loaded lesson content.

Presentation-only, by design (see CLAUDE.md "Praxis924 English + Hindi Learning
Language Feature"): this module NEVER touches Mentor OS, mastery, progress, or
scoring identity. It reads `LessonSectionTranslation` / `ExerciseTranslation`
rows keyed by (section_id|exercise_id, language) and, when a PUBLISHED
translation exists for the requested language, swaps the presented text —
falling back to the canonical English row whenever no translation exists yet
(missing/unpublished Hindi is never an error, just "not translated yet").

`answer` and `slot_key`/exercise identity are never overlaid — scoring must be
identical regardless of language.
"""
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.core.config import settings
from app.domains.curriculum.models.content import LessonSectionTranslation, ExerciseTranslation
from app.domains.curriculum.schemas.content import ContentLearnerOut, ExplainBlockOut
from app.domains.curriculum.services import explain_blocks
from app.domains.curriculum.services.exercise_content_hash import content_hash

SUPPORTED_LANGUAGES = ("en", "hi")


def resolve_language(requested: Optional[str], user_preferred: Optional[str]) -> str:
    """An explicit request always wins; otherwise fall back to the learner's
    stored preference; otherwise English. Unknown values collapse to English
    rather than erroring — a language toggle must never break a lesson page."""
    for candidate in (requested, user_preferred):
        if candidate and candidate in SUPPORTED_LANGUAGES:
            return candidate
    return "en"


def correct_option_index(options: Optional[list], answer: Optional[str]) -> Optional[int]:
    """Match `answer` into the CANONICAL (English) `options` by position,
    before any translation overlay touches the option text. See
    ExerciseOut.correct_option_index for why this exists — MCQ grading must
    survive `options` being displayed in a different language than `answer`."""
    if not options or not answer:
        return None
    target = answer.strip()
    texts = [(opt or "").strip() for opt in options]
    if target in texts:   # exact first: `list` and `List` can both be options
        return texts.index(target)
    lowered = [t.lower() for t in texts]
    return lowered.index(target.lower()) if target.lower() in lowered else None


def localize_learner_content(db: Session, item, language: str) -> ContentLearnerOut:
    """Build the learner-facing lesson payload, overlaying `language` text
    where a published translation exists. `item` is the ContentItem ORM
    object (already loaded/published-checked by the caller)."""
    out = ContentLearnerOut.model_validate(item)

    # Computed from the CANONICAL (English, pre-overlay) options/answer, for
    # EVERY language — this is a grading-correctness fix, not a Hindi-only
    # feature, so English callers get the same stable index too.
    versions = {e.id: content_hash(e) for e in item.exercises}
    for exercise in out.exercises:
        exercise.correct_option_index = correct_option_index(exercise.options, exercise.answer)
        exercise.content_version = versions.get(exercise.id)

    if language != "en":
        _overlay(db, item, out, language)

    # Last, because the blocks belong to the text the learner is shown.
    if settings.EXPLAIN_DIFFERENTLY_ENABLED:
        for section in out.sections:
            section.explain_blocks = [
                ExplainBlockOut(id=b.id, end_line=b.end_line) for b in explain_blocks.blocks_of(section)
            ]
    return out


def _overlay(db: Session, item, out: ContentLearnerOut, language: str) -> None:
    """Swap in the published `language` text, in place."""
    section_ids = [s.id for s in out.sections]
    exercise_ids = [e.id for e in out.exercises]

    section_translations = {}
    if section_ids:
        rows = (
            db.query(LessonSectionTranslation)
            .filter(
                LessonSectionTranslation.section_id.in_(section_ids),
                LessonSectionTranslation.language == language,
                LessonSectionTranslation.status == "published",
            )
            .all()
        )
        section_translations = {r.section_id: r for r in rows}

    exercise_translations = {}
    if exercise_ids:
        rows = (
            db.query(ExerciseTranslation)
            .filter(
                ExerciseTranslation.exercise_id.in_(exercise_ids),
                ExerciseTranslation.language == language,
                ExerciseTranslation.status == "published",
            )
            .all()
        )
        exercise_translations = {r.exercise_id: r for r in rows}

    current_version = getattr(item, "version", 1) or 1
    any_overlay_applied = False
    any_stale = False

    for section in out.sections:
        tr = section_translations.get(section.id)
        if tr is not None:
            section.content = tr.content
            any_overlay_applied = True
            if (tr.source_version or 1) < current_version:
                any_stale = True

    for exercise in out.exercises:
        tr = exercise_translations.get(exercise.id)
        if tr is None:
            continue
        exercise.question = tr.question
        if tr.options is not None:
            import json
            try:
                exercise.options = json.loads(tr.options)
            except Exception:
                pass
        if tr.solution is not None:
            exercise.solution = tr.solution
        # `answer` is deliberately never overlaid — scoring identity stays English.
        any_overlay_applied = True
        if (tr.source_version or 1) < current_version:
            any_stale = True

    # None (not False) when nothing was overlaid at all — "no translation yet"
    # and "translation is current" are different states and the UI should be
    # able to tell them apart (e.g. a "not translated" vs "may be outdated" notice).
    out.translation_stale = any_stale if any_overlay_applied else None
