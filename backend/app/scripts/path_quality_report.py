# Praxis924 — per-path content quality metrics.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# One table per learning path, so "is the engine getting better?" becomes a
# measured question instead of a remembered impression. Run it after generating
# and again after repairing a path; the delta between the two is the story.
#
# READ-ONLY. Never writes, never regenerates — safe to run against production.
#
# Two of the metrics cannot be derived by inspection and are surfaced honestly
# rather than guessed:
#   * Regenerated slots — belongs to a repair RUN, not to a lesson's current
#     state. `regenerate_flagged_slots` reports it per run; record it there.
#   * Manual fixes — a human editing an exercise leaves no marker distinguishing
#     it from generated content. Track it in the path's review notes.
#
# Usage:
#   python -m app.scripts.path_quality_report --framework <uuid>
#   python -m app.scripts.path_quality_report --all [--no-audit] [--markdown]

import argparse
import json
import logging
import sys
from uuid import UUID

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Framework
from app.domains.curriculum.services.exercise_validators import find_duplicate_questions, validate_exercise_item
from app.integrations.ai.llm_service import llm_service
from app.domains.curriculum.services.content_generation import MAX_SOURCE_CHARS

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("Praxis924.QualityReport")


def _items_of(lesson) -> list:
    items = []
    for ex in sorted(lesson.exercises, key=lambda e: e.order_index):
        options = ex.options
        if isinstance(options, str):
            try:
                options = json.loads(options)
            except Exception:
                options = None
        items.append({
            "question": ex.question, "answer": ex.answer, "options": options,
            "objective": ex.objective, "slot_key": ex.slot_key,
        })
    return items


def _lesson_content(lesson) -> str:
    parts = [
        (s.content or "").strip()
        for s in sorted(lesson.sections, key=lambda s: s.order_index)
        if (s.content or "").strip()
    ]
    return "\n\n".join(parts)[:MAX_SOURCE_CHARS]


def measure(framework, *, use_audit: bool) -> dict:
    lessons = sorted(framework.content_items, key=lambda c: c.order_index)
    stats = {
        "path": framework.name,
        "lessons": len(lessons),
        "sections": 0,
        "exercises": 0,
        "deterministic": 0,
        "advisories": 0,
        "ungenerated": 0,
        "empty_slots": 0,
    }
    for lesson in lessons:
        status = getattr(lesson.generation_status, "value", lesson.generation_status)
        if status != "generated":
            stats["ungenerated"] += 1
            continue
        stats["sections"] += len([s for s in lesson.sections if (s.content or "").strip()])
        items = _items_of(lesson)
        stats["exercises"] += len(items)
        stats["empty_slots"] += sum(1 for i in items if not str(i.get("question") or "").strip())

        for item in items:
            stats["deterministic"] += len(
                validate_exercise_item("mcq", item, label=item.get("slot_key") or "")
            )
        stats["deterministic"] += len(find_duplicate_questions(items))

        if use_audit and items:
            verdicts = llm_service.review_exercises(
                title=lesson.title, topic=lesson.topic or "",
                lesson_content=_lesson_content(lesson), exercises=items,
            )
            if verdicts is None:
                stats["advisories"] = None if stats["advisories"] is None else stats["advisories"]
                logger.warning("  audit unavailable for '%s'", lesson.title)
            else:
                stats["advisories"] += len(verdicts)
    if not use_audit:
        stats["advisories"] = None
    return stats


def _render(rows: list, markdown: bool) -> str:
    headers = ["Path", "Lessons", "Exercises", "Deterministic", "LLM advisories"]
    body = []
    for s in rows:
        body.append([
            s["path"],
            str(s["lessons"]) + (f" (+{s['ungenerated']} ungen)" if s["ungenerated"] else ""),
            str(s["exercises"]),
            str(s["deterministic"]),
            "-" if s["advisories"] is None else str(s["advisories"]),
        ])
    widths = [max(len(h), *(len(r[i]) for r in body)) if body else len(h)
              for i, h in enumerate(headers)]
    sep = "|" + "|".join("-" * (w + 2) for w in widths) + "|" if not markdown else \
          "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    line = lambda cells: "| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths)) + " |"
    return "\n".join([line(headers), sep] + [line(r) for r in body])


def main() -> int:
    parser = argparse.ArgumentParser(description="Per-path content quality metrics (read-only).")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--framework", help="Measure one learning path")
    scope.add_argument("--all", action="store_true", help="Measure every path that has lessons")
    parser.add_argument("--no-audit", action="store_true",
                        help="Skip the LLM advisory count (deterministic metrics only, zero tokens)")
    parser.add_argument("--markdown", action="store_true", help="Emit a Markdown table")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        query = db.query(Framework)
        if args.framework:
            query = query.filter(Framework.id == UUID(args.framework))
        frameworks = [f for f in query.all() if args.framework or f.content_items]
        if not frameworks:
            logger.error("No learning path found for that scope.")
            return 1

        rows = []
        for framework in sorted(frameworks, key=lambda f: f.name):
            logger.info("Measuring: %s", framework.name)
            rows.append(measure(framework, use_audit=not args.no_audit))

        print()
        print(_render(rows, args.markdown))
        print()
        totals = {k: sum(r[k] for r in rows) for k in ("lessons", "exercises", "deterministic")}
        print(f"Totals: {totals['lessons']} lessons, {totals['exercises']} exercises, "
              f"{totals['deterministic']} deterministic issue(s) outstanding.")
        print("Not derivable by inspection — record these per run: regenerated slots "
              "(reported by regenerate_flagged_slots), manual fixes (path review notes).")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
