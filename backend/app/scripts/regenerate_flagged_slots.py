# Praxis924 — regenerate ONLY the exercise slots a quality gate flagged.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Repairs already-generated lessons after a gate is added, without paying to
# regenerate content that was already fine. Two detectors, matching the pipeline:
#   * B6 — deterministic validators (`exercise_validators`), zero tokens.
#   * B7 — the answer audit (`llm_service.review_exercises`), one call per lesson.
#
# UPDATE-ONLY BY DESIGN. It never inserts, never deletes, and only touches rows
# whose (lesson_id, slot_key) already exists — so `Exercise.id` is preserved and
# `exercise_attempts` stay attached to their history (see ADR 0010). A slot whose
# replacement fails every gate keeps its current exercise rather than being emptied.
#
# Usage:
#   python -m app.scripts.regenerate_flagged_slots --framework <uuid> [--dry-run]
#   python -m app.scripts.regenerate_flagged_slots --lesson <uuid> --no-audit

import argparse
import json
import logging
import sys
from uuid import UUID

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Exercise
from app.domains.curriculum.services.content_generation import MAX_SOURCE_CHARS, is_valid_exercise_item
from app.domains.curriculum.services.exercise_validators import find_duplicate_questions, is_clean_exercise_item, validate_exercise_item
from app.integrations.ai.llm_service import llm_service

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("Praxis924.SlotRepair")

MAX_ATTEMPTS = 3


def _item_of(exercise) -> dict:
    options = exercise.options
    if isinstance(options, str):
        try:
            options = json.loads(options)
        except Exception:
            options = None
    return {
        "question": exercise.question,
        "answer": exercise.answer,
        "options": options,
        "objective": exercise.objective,
        "slot_key": exercise.slot_key,
    }


def _lesson_content(lesson) -> str:
    parts = [
        (s.content or "").strip()
        for s in sorted(lesson.sections, key=lambda s: s.order_index)
        if (s.content or "").strip()
    ]
    return "\n\n".join(parts)[:MAX_SOURCE_CHARS]


def _flagged_slots(lesson, items: list, *, use_audit: bool, trust_audit: bool) -> dict:
    """slot_key -> reason, for every slot the DETERMINISTIC gate rejects.

    Audit (B7) verdicts are printed but deliberately excluded unless `trust_audit`
    — see backlog B10. They are advice for a human, not a mandate to rewrite
    content; this reviewer has asserted confident falsehoods about correct
    exercises, and acting on those would make the curriculum worse."""
    flagged: dict = {}

    for item in items:
        kind = "mcq"
        for finding in validate_exercise_item(kind, item, label=item.get("slot_key") or ""):
            flagged.setdefault(item["slot_key"], finding["note"])

    # A duplicate pair: repair the LATER slot and leave the original standing.
    for finding in find_duplicate_questions(items):
        for item in reversed(items):
            if str(item.get("question", ""))[:100] in finding["note"]:
                flagged.setdefault(item["slot_key"], finding["note"])
                break

    if use_audit:
        verdicts = llm_service.review_exercises(
            title=lesson.title, topic=lesson.topic or "",
            lesson_content=_lesson_content(lesson), exercises=items,
        )
        if verdicts is None:
            logger.warning("  audit unavailable for '%s' — deterministic findings only", lesson.title)
        for verdict in verdicts or []:
            item = items[verdict["index"]]
            label = "AUDIT" if trust_audit else "ADVISORY (not repaired)"
            logger.info("    %s %s [%s] %s",
                        label, item["slot_key"], verdict["verdict"], verdict["note"][:150])
            if trust_audit:
                flagged[item["slot_key"]] = f"[{verdict['verdict']}] {verdict['note']}"
    return flagged


def _regenerate(exercise, lesson, *, peers: list, source: str) -> dict | None:
    """One replacement item that clears both gates, or None to keep the original."""
    asked = [str(p.get("question", "")) for p in peers]
    asked.append(str(exercise.question or ""))
    for _attempt in range(MAX_ATTEMPTS):
        items = llm_service.generate_exercises(
            kind="mcq", kind_label="multiple-choice (MCQ)", title=lesson.title,
            topic=lesson.topic or "", source=source, count=1,
            lesson_content=_lesson_content(lesson),
            objective=exercise.objective or "", avoid=asked,
        )
        candidate = items[0] if items else None
        if not candidate:
            continue
        candidate.setdefault("objective", exercise.objective or "")
        if is_valid_exercise_item("mcq", candidate) and is_clean_exercise_item(
            "mcq", candidate, against=peers
        ):
            return candidate
        question = str(candidate.get("question", "")).strip()
        if question:
            asked.append(question)
    return None


def repair_lesson(db, lesson, *, use_audit: bool, trust_audit: bool, dry_run: bool) -> tuple:
    exercises = [e for e in sorted(lesson.exercises, key=lambda e: e.order_index) if e.slot_key]
    if not exercises:
        return 0, 0
    items = [_item_of(e) for e in exercises]
    flagged = _flagged_slots(lesson, items, use_audit=use_audit, trust_audit=trust_audit)
    if not flagged:
        logger.info("  clean — nothing to repair")
        return 0, 0

    logger.info("  %s slot(s) flagged: %s", len(flagged), ", ".join(sorted(flagged)))
    if dry_run:
        for slot_key, reason in sorted(flagged.items()):
            logger.info("    %s — %s", slot_key, reason[:150])
        return len(flagged), 0

    repaired = 0
    for exercise in exercises:
        if exercise.slot_key not in flagged:
            continue
        peers = [i for i in items if i["slot_key"] != exercise.slot_key]
        replacement = _regenerate(exercise, lesson, peers=peers, source="")
        if not replacement:
            logger.warning("    %s — regeneration failed, keeping the original", exercise.slot_key)
            continue
        exercise.question = str(replacement["question"]).strip()
        exercise.answer = str(replacement["answer"]).strip()
        if isinstance(replacement.get("options"), list):
            # options is a TEXT column holding a JSON array STRING. Assigning the raw list
            # let psycopg adapt it to a Postgres array literal ('{"a","b"}') — unparseable as
            # JSON, so every reader saw [] and a pool round-trip nulled it. That is exactly
            # how 33 optionless MCQs shipped. Always serialize.
            exercise.options = json.dumps(replacement["options"], ensure_ascii=False)
        if replacement.get("solution"):
            exercise.solution = str(replacement["solution"]).strip()
        # Keep the in-memory corpus current so the next repair in this lesson
        # cannot duplicate a question written moments ago.
        for item in items:
            if item["slot_key"] == exercise.slot_key:
                item.update({
                    "question": exercise.question,
                    "answer": exercise.answer,
                    "options": exercise.options,
                })
        repaired += 1
        logger.info("    %s — replaced", exercise.slot_key)
    db.commit()
    return len(flagged), repaired


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate only quality-flagged exercise slots.")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--framework", help="Repair every lesson in this framework")
    scope.add_argument("--lesson", help="Repair a single lesson")
    parser.add_argument("--dry-run", action="store_true", help="Report findings, change nothing")
    parser.add_argument("--no-audit", action="store_true",
                        help="Skip the LLM audit entirely — deterministic checks only")
    parser.add_argument("--trust-audit", action="store_true",
                        help="Let audit verdicts drive repairs too. OFF by default (backlog B10): "
                             "the reviewer has produced confident false positives, so its verdicts "
                             "are advisory until its reliability is measured independently.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        query = db.query(ContentItem)
        if args.framework:
            query = query.filter(ContentItem.framework_id == UUID(args.framework))
        else:
            query = query.filter(ContentItem.id == UUID(args.lesson))
        lessons = query.order_by(ContentItem.order_index, ContentItem.slug).all()
        if not lessons:
            logger.error("No lessons found for that scope.")
            return 1

        total_flagged = total_repaired = 0
        for lesson in lessons:
            logger.info("\nLesson %s: %s", lesson.order_index + 1, lesson.title)
            flagged, repaired = repair_lesson(
                db, lesson, use_audit=not args.no_audit,
                trust_audit=args.trust_audit, dry_run=args.dry_run,
            )
            total_flagged += flagged
            total_repaired += repaired

        verb = "would repair" if args.dry_run else "repaired"
        logger.info("\n%s slot(s) flagged, %s %s.", total_flagged, verb, total_repaired)
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
