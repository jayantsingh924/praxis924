# Praxis924 — structured lesson generation pipeline.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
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
from app.domains.curriculum.models.content import ContentItem, Framework, Technology, LessonSection, Exercise, SectionType, ExerciseType, GenerationStatus, LessonLevel, ContentStatus
from app.domains.curriculum.repositories.content_repository import content_repository
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.services.exercise_planner import exercise_planner
from app.domains.curriculum.services.datasource_service import retrieve, framework_has_data
from app.domains.curriculum.services.visual_preservation import preserve_visuals, describe_visuals
from app.core.exceptions import ResourceNotFoundError, ValidationError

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
#
# Each section has ONE job, and the jobs must not overlap — the 2026-08-14 production
# feedback (screenshots of a real "Getting Started with Python" lesson) was that the same
# "install -> verify -> run" narrative got taught, then re-demonstrated, then re-listed, then
# re-summarized: four passes over one fact instead of four sections each pulling their own
# weight. TEACH (Main Explanation) -> SHOW (Practical Example) -> COMPRESS (Key Points) ->
# RECAP, never reteach (Summary). See llm_service._density_block for the per-section size/role
# rules enforced in the actual generation prompt.
SECTION_PLAN = [
    (SectionType.main_explanation, "Main Explanation",
     "TEACH the concept: explain what it is and why it matters, scoped to exactly what this "
     "lesson's title promises — not a survey of everything related to it."),
    (SectionType.practical_explanation, "Practical Example",
     "SHOW the concept from Main Explanation in action with ONE small, focused runnable example "
     "and a walkthrough. For each step say what to do, why, and what the learner should see "
     "after it. Any output shown must be exactly what the code above it produces, and every "
     "command must work on a fresh, current install. End with one or two sentences under the "
     "heading 'What did you build?' instead of a summary. Do not introduce a new concept, tool, or syntax feature this lesson "
     "hasn't already taught, even briefly — that belongs to whichever lesson owns it."),
    (SectionType.key_principles, "Key Points / Rules / Principles",
     "COMPRESS the lesson into 3-5 short, memorable bullet points — do not reteach or "
     "re-explain what Main Explanation and Practical Example already covered."),
    (SectionType.summary, "Summary",
     "RECAP in 2-4 sentences of plain prose how the lesson's main ideas connect: what leads to what, "
     "and what problem they solve together. No heading, list or code, and never the Key Points again: "
     "they are right above it on the learner's page."),
]


def is_valid_exercise_item(kind: str, item: dict) -> bool:
    """Reject AI-generated exercise items that would be unanswerable: a blank/missing
    answer, or an MCQ whose answer doesn't match any of its own options. Persisting
    these silently produces exercises learners can never pass."""
    if not isinstance(item, dict):
        return False
    # A question is mandatory — the model sometimes emits an item with a valid answer/options
    # but a blank question; persisting it gives the learner an unanswerable, textless exercise.
    if not str(item.get("question", "")).strip():
        return False
    answer = item.get("answer")
    if answer is None or not str(answer).strip():
        return False
    if kind == ExerciseType.mcq.value:
        options = item.get("options")
        if not isinstance(options, list) or not options:
            return False
        norm = {str(o).strip().casefold() for o in options}
        if str(answer).strip().casefold() not in norm:
            return False
    return True


class LLMUnavailableError(RuntimeError):
    """Raised when a configured LLM provider fails mid-generation (e.g. HF quota/402,
    network) so the lesson is marked failed and stays re-runnable — rather than being
    silently persisted with placeholder content."""


class ExerciseCardinalityError(RuntimeError):
    """Raised when a lesson generation run cannot fill every planned exercise slot
    (target 10, `exercise_planner.plan_exercises(..., target_count=10)`) within its
    bounded retry budget. "10 interactive exercises" is a product/UI contract, not a
    tuning knob — a run that only produces 6-8 valid exercises must fail and stay
    re-runnable, the same as an LLM outage, rather than silently persist as
    `generated` with fewer exercises than the contract promises (owner ruling,
    2026-08-15, after the pilot regenerations measured exactly this shortfall)."""


def _parse_exclusions(raw_content: str) -> list[str]:
    """Pull the `exclusions:` line out of a lesson's raw_content seed.

    apply-lesson-plan writes exclusions as `exclusions: a, b, c`. They are parsed back
    here rather than left inline so section generation can present them as a hard rule,
    not as source text the model reads as content. Absent/empty line => no constraint."""
    for line in (raw_content or "").splitlines():
        if line.lower().startswith("exclusions:"):
            return [t.strip() for t in line.split(":", 1)[1].split(",") if t.strip()]
    return []


def _generate_one_section(section_type, label, instructions, *, title, topic, source, level,
                          previously_written="", exclusions=None):
    """Generate a section and run the AI review/improve loop. Returns (content, score, rounds)."""
    content = llm_service.generate_section(
        section_label=label, instructions=instructions, title=title, topic=topic, source=source, level=level,
        previously_written=previously_written, exclusions=exclusions,
    )
    if content is None:
        raise LLMUnavailableError(
            f"LLM unavailable while generating the '{label}' section "
            "(Hugging Face quota/network). Lesson left re-runnable."
        )
    score = llm_service.score_section(section_label=label, content=content, title=title, level=level)
    rounds = 0
    while score < SCORE_THRESHOLD and rounds < MAX_IMPROVE_ROUNDS:
        rounds += 1
        logger.info("Section '%s' scored %s (<%s); improvement round %s", label, score, SCORE_THRESHOLD, rounds)
        # Exclusions bind the improve pass too — otherwise a rewrite can reintroduce an
        # excluded topic the first draft correctly avoided.
        content = llm_service.improve_section(
            section_label=label, content=content, source=source, score=score, title=title, level=level,
            exclusions=exclusions, previously_written=previously_written,
        )
        score = llm_service.score_section(section_label=label, content=content, title=title, level=level)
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
        level = getattr(lesson.level, "value", lesson.level) or "basic"

        # Ground the source in the framework's linked dataset when available.
        source = _build_source(db, lesson)
        # Topics the reviewer reserved for other lessons/paths — a hard constraint on
        # every section, not a hint (ADR 0013 clause 4).
        exclusions = _parse_exclusions(lesson.raw_content or "")

        # Clear any previous generation output (regeneration).
        db.query(LessonSection).filter(LessonSection.lesson_id == lesson.id).delete()
        db.query(Exercise).filter(Exercise.lesson_id == lesson.id).delete()
        db.commit()

        # 3 + 4. Generate sections with the review loop.
        section_texts = []
        for order, (section_type, label, instructions) in enumerate(SECTION_PLAN):
            previously_written = "\n\n".join(section_texts)[-1500:]
            content, score, rounds = _generate_one_section(
                section_type, label, instructions, title=title, topic=topic, source=source, level=level,
                previously_written=previously_written, exclusions=exclusions,
            )
            section_texts.append(f"### {label}\n{content}")
            db.add(LessonSection(
                lesson_id=lesson.id,
                section_type=section_type,
                content=content,
                score=score,
                rounds=rounds,
                order_index=order,
            ))
        db.commit()

        # Ground exercises in what the lesson actually taught, not just the raw source.
        lesson_content = "\n\n".join(section_texts)[:MAX_SOURCE_CHARS]

        # 5. Extract metadata and plan exercises dynamically.
        raw_metadata = llm_service.extract_lesson_metadata(title, lesson_content)
        validated_metadata = exercise_planner.validate_metadata(raw_metadata)
        exercise_slots = exercise_planner.plan_exercises(validated_metadata, target_count=10)

        # Log details of the dynamic exercise allocation
        logger.info(
            "Exercise Plan resolved for '%s': type=%s capabilities=%s slots=%s",
            title, validated_metadata.lesson_type, validated_metadata.exercise_capabilities, len(exercise_slots)
        )

        order = 0
        for slot in exercise_slots:
            items = llm_service.generate_exercises(
                kind=slot.exercise_type.value,
                kind_label=slot.kind_label,
                title=title,
                topic=topic,
                source=source,
                count=1,
                lesson_content=lesson_content,
                objective=slot.objective,
                cognitive_angle=slot.cognitive_angle,
            )
            if items is None:  # provider configured but failed — don't persist junk
                raise LLMUnavailableError(f"LLM unavailable generating {slot.kind_label} exercises")
            for item in items:
                if not isinstance(item, dict):
                    continue
                options = item.get("options")
                options_str = json.dumps(options) if isinstance(options, list) and options else None
                db.add(Exercise(
                    lesson_id=lesson.id,
                    exercise_type=slot.exercise_type,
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


def revise_section_content(db: Session, section_id: UUID, instruction: str) -> LessonSection:
    """AI-revise one section following a free-form admin instruction.

    Keeps the section grounded in the lesson's source. Raises LLMUnavailableError
    when no provider is configured or the call fails — the section is never
    overwritten with junk."""
    section = content_repository.get_section(db, section_id)
    if not section:
        raise ResourceNotFoundError("Section not found")
    if not (section.content or "").strip():
        raise ValidationError("Section has no content yet — generate the lesson first")

    lesson = db.query(ContentItem).filter(ContentItem.id == section.lesson_id).first()
    if not lesson:
        raise ResourceNotFoundError("Lesson not found")

    label = next(
        (lbl for stype, lbl, _instr in SECTION_PLAN if stype == section.section_type),
        section.section_type.value,
    )
    source = _build_source(db, lesson)
    revised = llm_service.revise_section(
        section_label=label, content=section.content, instruction=instruction,
        title=lesson.title, topic=lesson.topic or "", source=source,
        # Teaching Connection: tell the model which hand-authored visuals this section
        # already has so its rewrite introduces and interprets them. The blocks
        # themselves are re-spliced by preserve_visuals() — this is context only.
        existing_visuals=describe_visuals(section.content),
    )
    if revised is None:
        raise LLMUnavailableError(
            "The AI provider is unavailable (or no provider is configured) — the section was left unchanged."
        )

    # Same 2026-08-25 regression as the generate path: `revise_section` is given the
    # section's markdown but the LLM's prompt has no notion of `visual:` fences, so its
    # rewrite drops them. Splice them back deterministically before persisting — a
    # revise must not be a way to silently delete hand-authored teaching visuals.
    section.content = preserve_visuals(revised, section.content)
    # Re-score so the quality badge reflects the revised content.
    level = getattr(lesson.level, "value", lesson.level) or "basic"
    section.score = llm_service.score_section(
        section_label=label, content=revised, title=lesson.title, level=level
    )
    db.add(section)
    lesson.version = (lesson.version or 1) + 1
    db.add(lesson)
    db.commit()
    db.refresh(section)
    return section


def preview_section_revision(db: Session, section_id: UUID, instruction: str) -> dict:
    """Compute an AI revision for one section WITHOUT persisting it — returns
    {"current": ..., "proposed": ...} so the admin can review the diff and decide.
    The DB is never written here; Accept persists the approved text via the normal
    section-update path. Shares the exact revise logic of `revise_section_content`,
    minus the write. Raises LLMUnavailableError when no provider is available."""
    section = content_repository.get_section(db, section_id)
    if not section:
        raise ResourceNotFoundError("Section not found")
    if not (section.content or "").strip():
        raise ValidationError("Section has no content yet — generate the lesson first")

    lesson = db.query(ContentItem).filter(ContentItem.id == section.lesson_id).first()
    if not lesson:
        raise ResourceNotFoundError("Lesson not found")

    label = next(
        (lbl for stype, lbl, _instr in SECTION_PLAN if stype == section.section_type),
        section.section_type.value,
    )
    source = _build_source(db, lesson)
    revised = llm_service.revise_section(
        section_label=label, content=section.content, instruction=instruction,
        title=lesson.title, topic=lesson.topic or "", source=source,
        # Teaching Connection: tell the model which hand-authored visuals this section
        # already has so its rewrite introduces and interprets them. The blocks
        # themselves are re-spliced by preserve_visuals() — this is context only.
        existing_visuals=describe_visuals(section.content),
    )
    if revised is None:
        raise LLMUnavailableError(
            "The AI provider is unavailable (or no provider is configured) — no revision was produced."
        )
    # Preserve here too, or the diff shows visuals being deleted and accepting the
    # preview (which persists `proposed` verbatim via PATCH /content/sections/{id})
    # really would delete them. Preview must equal what Accept writes.
    return {"current": section.content, "proposed": preserve_visuals(revised, section.content)}


_EX_LABELS = {
    ExerciseType.mcq: "multiple-choice",
    ExerciseType.fill_blank: "fill-in-the-blank",
    ExerciseType.calculation: "calculation",
}


def revise_exercise_content(db: Session, exercise_id: UUID, instruction: str) -> Exercise:
    """AI-revise one exercise following a free-form admin instruction
    (e.g. "make it harder", "fix the wrong answer", "improve the distractors").

    Keeps the exercise grounded in the lesson. Raises LLMUnavailableError when no
    provider is configured or the call fails, and ValidationError if the AI returns
    an unanswerable item — the exercise is never overwritten with junk."""
    exercise = content_repository.get_exercise(db, exercise_id)
    if not exercise:
        raise ResourceNotFoundError("Exercise not found")

    lesson = db.query(ContentItem).filter(ContentItem.id == exercise.lesson_id).first()
    if not lesson:
        raise ResourceNotFoundError("Lesson not found")

    # Exercise.options is stored as a JSON-array string — parse it back to a list.
    options: list = []
    if exercise.options:
        try:
            parsed = json.loads(exercise.options)
            if isinstance(parsed, list):
                options = parsed
        except (ValueError, TypeError):
            options = []

    kind = exercise.exercise_type
    source = _build_source(db, lesson)
    lesson_content = "\n\n".join((s.content or "") for s in lesson.sections)
    revised = llm_service.revise_exercise(
        kind=kind.value, kind_label=_EX_LABELS.get(kind, kind.value),
        question=exercise.question, options=options,
        answer=exercise.answer or "", solution=exercise.solution or "",
        instruction=instruction, title=lesson.title, topic=lesson.topic or "",
        source=source, lesson_content=lesson_content,
    )
    if revised is None:
        raise LLMUnavailableError(
            "The AI provider is unavailable (or no provider is configured) — the exercise was left unchanged."
        )

    # Normalize the AI output, then guard against unanswerable items before persisting.
    new_options = revised.get("options") if kind == ExerciseType.mcq else None
    if kind == ExerciseType.mcq and not isinstance(new_options, list):
        new_options = options
    candidate = {
        "question": str(revised.get("question") or exercise.question).strip(),
        "options": new_options,
        "answer": str(revised.get("answer") or "").strip() or (exercise.answer or ""),
        "solution": str(revised.get("solution") or exercise.solution or "").strip() or None,
    }
    if not is_valid_exercise_item(kind.value, candidate):
        raise ValidationError(
            "The AI returned an invalid exercise (blank answer, or an answer that matches no option) — "
            "the exercise was left unchanged. Try rephrasing your instruction."
        )

    updated = content_repository.update_exercise(db, exercise, candidate)
    lesson.version = (lesson.version or 1) + 1
    db.add(lesson)
    db.commit()
    db.refresh(updated)
    return updated


def create_syllabus(db: Session, framework: Framework, subject: str, notes: str = "") -> list:
    """Generate an ordered course outline and create lesson drafts under the framework.
    Synchronous (one LLM call). Returns the created ContentItem rows."""
    tech = framework.domain.technology if framework.domain else None
    outline = llm_service.generate_syllabus(
        subject=subject, technology=tech.name if tech else "", framework=framework.name, notes=notes,
    )
    if outline is None:
        raise LLMUnavailableError(
            "The AI provider failed to generate a syllabus outline (network/quota issue). "
            "No lessons were created — try again."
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


MAX_RESTRUCTURE_LESSONS = 50


def propose_syllabus_restructure(db: Session, framework: Framework, feedback: str) -> dict:
    """Ask the AI to restructure this framework's syllabus per external reviewer
    feedback. Pure PREVIEW — nothing is persisted. Returns the proposed plan with
    per-lesson actions (keep/rename/add) and the list of removals."""
    lessons = content_repository.list_content(db, framework.id)
    if not lessons:
        raise ValidationError("This framework has no lessons to restructure — generate a syllabus first")

    tech = framework.domain.technology if framework.domain else None
    subject = f"{tech.name if tech else ''} / {framework.name}".strip(" /")
    catalog = [
        {"id": str(l.id), "title": l.title, "topic": l.topic or "",
         "level": getattr(l.level, "value", l.level)}
        for l in lessons
    ]

    result = llm_service.restructure_syllabus(
        subject=subject, lessons=catalog, feedback=feedback, max_lessons=MAX_RESTRUCTURE_LESSONS,
    )
    if result is None:
        raise LLMUnavailableError(
            "The AI provider is unavailable (or returned an unusable plan) — the syllabus was left unchanged."
        )

    by_id = {str(l.id): l for l in lessons}
    seen_ids: set[str] = set()
    plan: list[dict] = []
    for item in result["lessons"][:MAX_RESTRUCTURE_LESSONS]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        level = str(item.get("level", "basic")).strip().lower()
        if level not in _VALID_LEVELS:
            level = "basic"
        raw_id = item.get("id")
        lesson_id = str(raw_id) if raw_id else None
        # Only accept ids that really belong to this framework, once each.
        if lesson_id and (lesson_id not in by_id or lesson_id in seen_ids):
            lesson_id = None
        existing = by_id.get(lesson_id) if lesson_id else None
        if lesson_id:
            seen_ids.add(lesson_id)
        plan.append({
            "id": lesson_id,
            "title": title,
            "topic": str(item.get("topic", "") or "").strip(),
            "level": level,
            "summary": (str(item.get("summary")).strip() if item.get("summary") else None),
            "action": ("add" if not existing else ("rename" if existing.title != title else "keep")),
            "old_title": existing.title if existing else None,
        })

    if not plan:
        raise LLMUnavailableError("The AI returned an empty plan — the syllabus was left unchanged.")

    removed = [
        {"id": str(l.id), "title": l.title}
        for l in lessons if str(l.id) not in seen_ids
    ]
    return {
        "rationale": result.get("rationale") if isinstance(result.get("rationale"), str) else None,
        "lessons": plan,
        "removed": removed,
    }


def apply_syllabus_restructure(db: Session, framework: Framework, plan_lessons: list) -> dict:
    """Apply a previewed restructure plan: update/rename kept lessons (their generated
    content and slug are preserved), create drafts for new ones, DELETE lessons not in
    the plan, and set the new order. Lessons mid-generation are never deleted."""
    existing = {str(l.id): l for l in content_repository.list_content(db, framework.id)}
    kept_ids: set[str] = set()
    created = updated = 0
    subject = framework.name

    for idx, item in enumerate(plan_lessons[:MAX_RESTRUCTURE_LESSONS]):
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        topic = str(item.get("topic", "") or subject).strip()
        level = str(item.get("level", "basic")).strip().lower()
        if level not in _VALID_LEVELS:
            level = "basic"
        summary = (str(item.get("summary")).strip() if item.get("summary") else None)
        raw_id = item.get("id")
        lesson_id = str(raw_id) if raw_id else None

        row = existing.get(lesson_id) if lesson_id else None
        if row and lesson_id not in kept_ids:
            kept_ids.add(lesson_id)
            changed = (
                row.title != title or (row.topic or "") != topic
                or getattr(row.level, "value", row.level) != level
                or row.order_index != idx
                or (summary and (row.summary or "") != summary)
            )
            if changed:
                row.title = title
                row.topic = topic
                row.level = LessonLevel(level)
                row.order_index = idx
                if summary:
                    row.summary = summary
                db.add(row)
                updated += 1
        else:
            seed = (
                f"subject: {subject}\nframework: {framework.name}\n"
                f"lesson: {title}\ntopic: {topic}\nlevel: {level}"
            )
            content_repository.create_content(
                db,
                framework_id=framework.id,
                data={
                    "title": title,
                    "slug": None,
                    "topic": topic,
                    "summary": summary,
                    "level": LessonLevel(level),
                    "order_index": idx,
                    "content_format": "text",
                    "raw_content": seed,
                    "status": ContentStatus.draft,
                    "generation_status": GenerationStatus.pending,
                },
            )
            created += 1

    # Delete everything the plan dropped — except lessons mid-generation.
    removed = 0
    skipped: list[str] = []
    for lid, row in existing.items():
        if lid in kept_ids:
            continue
        if row.generation_status == GenerationStatus.generating:
            skipped.append(row.title)
            continue
        db.delete(row)
        removed += 1

    db.commit()
    logger.info(
        "Restructured framework %s: %s created, %s updated, %s removed (%s skipped)",
        framework.id, created, updated, removed, len(skipped),
    )
    return {
        "created": created,
        "updated": updated,
        "removed": removed,
        "skipped": skipped,
        "message": (
            f"Syllabus updated — {created} new draft(s), {updated} lesson(s) updated, {removed} removed."
            + (f" Skipped (mid-generation): {', '.join(skipped)}." if skipped else "")
            + (" Use Generate all to write content for the new drafts." if created else "")
        ),
    }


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
            .order_by(ContentItem.order_index, ContentItem.slug)
            .all()
        )
        ids = [l.id for l in lessons]
    finally:
        db.close()

    logger.info("Bulk-generating %s lesson(s) for framework %s", len(ids), framework_id)
    for cid in ids:
        generate_lesson(cid)  # each opens its own session; sequential
