# -*- coding: utf-8 -*-
"""Freeze published `hi` translations into a portable, self-verifying artifact.

WHY THIS SHAPE (read before changing it):

  * **Keyed by BUSINESS KEY, never UUID.** `import_content_pool` upserts by
    `technology.slug → domain.slug → framework.slug → lesson.slug → (section_type | slot_key)`
    and mints FRESH UUIDs for any row it creates. So production's
    `LessonSection.id` / `Exercise.id` are almost certainly DIFFERENT from local's
    for the very same lesson. Promoting translation rows by UUID would either blow
    up on the FK or — far worse — silently attach a translation to the wrong row.
    Same principle as ADR 0010 (slot_key is the business identity; the UUID only
    answers "which row").

  * **Carries the ENGLISH content hash, not `source_version`.** `ContentItem.version`
    is an environment-local counter — it increments on every local regeneration, so
    local v8 and prod v3 can hold byte-identical English. Comparing versions across
    environments produces false "stale" for nearly everything. The honest question is
    "was this translation made from the same English text production currently has?",
    which is a CONTENT comparison. We reuse the CCSS canonical hash (ADR 0016) rather
    than inventing a second hashing scheme.

Run READ-ONLY on the source (local) env:
    python export_translations.py > translations_hi.json
"""
import hashlib
import json
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseTranslation, Framework, LessonSection, LessonSectionTranslation, Technology

LANGUAGE = "hi"


def _sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def main() -> None:
    db = SessionLocal()
    out = {
        "language": LANGUAGE,
        "format_version": 1,
        "note": (
            "Keyed by business key. Each entry carries english_sha256 of the English "
            "source the translation was made from; the importer MUST compare it against "
            "the target DB's English text and refuse any mismatch."
        ),
        "lessons": [],
    }
    totals = {"lessons": 0, "sections": 0, "exercises": 0, "skipped_unpublished_lesson": 0}

    lessons = (
        db.query(ContentItem, Framework.slug, Domain.slug, Technology.slug)
        .join(Framework, ContentItem.framework_id == Framework.id)
        .join(Domain, Framework.domain_id == Domain.id)
        .join(Technology, Domain.technology_id == Technology.id)
        .filter(ContentItem.status == ContentStatus.published)
        .all()
    )

    for item, fw_slug, domain_slug, tech_slug in lessons:
        sections = db.query(LessonSection).filter(LessonSection.lesson_id == item.id).all()
        exercises = db.query(Exercise).filter(Exercise.lesson_id == item.id).all()
        if not sections:
            continue

        sec_rows, ex_rows = [], []

        for sec in sections:
            tr = (
                db.query(LessonSectionTranslation)
                .filter(
                    LessonSectionTranslation.section_id == sec.id,
                    LessonSectionTranslation.language == LANGUAGE,
                    LessonSectionTranslation.status == "published",
                )
                .first()
            )
            if not tr:
                continue
            sec_rows.append({
                "section_type": sec.section_type.value,
                "english_sha256": _sha(sec.content),
                "content": tr.content,
            })

        for ex in exercises:
            tr = (
                db.query(ExerciseTranslation)
                .filter(
                    ExerciseTranslation.exercise_id == ex.id,
                    ExerciseTranslation.language == LANGUAGE,
                    ExerciseTranslation.status == "published",
                )
                .first()
            )
            if not tr:
                continue
            if not ex.slot_key:
                # No business key -> cannot be matched in another environment at all.
                # Reported rather than guessed at.
                print(f"WARN: exercise {ex.id} has NULL slot_key; skipped", file=sys.stderr)
                continue
            ex_rows.append({
                "slot_key": ex.slot_key,
                # The ANSWER is deliberately included as a cross-check only — the importer
                # must verify it matches the target's English answer and must never write it.
                "english_answer_sha256": _sha(ex.answer),
                "english_question_sha256": _sha(ex.question),
                "question": tr.question,
                "options": json.loads(tr.options) if tr.options else None,
                "solution": tr.solution,
            })

        if not sec_rows and not ex_rows:
            continue

        out["lessons"].append({
            "technology_slug": tech_slug,
            "domain_slug": domain_slug,
            "framework_slug": fw_slug,
            "lesson_slug": item.slug,
            "lesson_title": item.title,
            "source_version_local": item.version,   # informational ONLY, never a gate
            "sections": sec_rows,
            "exercises": ex_rows,
        })
        totals["lessons"] += 1
        totals["sections"] += len(sec_rows)
        totals["exercises"] += len(ex_rows)

    out["totals"] = totals
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print(
        f"EXPORT: {totals['lessons']} lessons / {totals['sections']} sections / "
        f"{totals['exercises']} exercises",
        file=sys.stderr,
    )
    db.close()


if __name__ == "__main__":
    main()
