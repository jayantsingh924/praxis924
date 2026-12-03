# -*- coding: utf-8 -*-
"""Promote frozen `hi` translations into a target DB — DRY-RUN BY DEFAULT.

Run this ON the target box (ADR 0014: local is never pointed at production).

    # 1. DRY RUN — writes nothing, prints exactly what would change
    python promote_translations.py translations_hi.json

    # 2. Only after the dry run is clean AND pg_dump has been taken:
    python promote_translations.py translations_hi.json --execute

SAFETY PROPERTIES (each one exists because of a specific hazard):

  * **Matches by BUSINESS KEY, never UUID.** `import_content_pool` mints fresh UUIDs
    per environment, so prod's section/exercise ids differ from the source env's.
    Matching by UUID would attach translations to the wrong rows.
  * **Refuses on English drift.** Every entry carries `english_sha256` of the text it
    was translated from. If the target's English differs, that translation is REPORTED
    AND SKIPPED — never written. This replaces cross-env `version` comparison, which is
    meaningless (version is an environment-local counter).
  * **Never writes English.** Only `lesson_section_translations` / `exercise_translations`
    rows are touched. `answer`, `slot_key`, options order, progress, mastery, attempts,
    users and all English content are untouched by construction — this script has no
    write path to them.
  * **Single transaction.** With --execute, all writes commit together or not at all.
  * **Idempotent.** Re-running upserts the same rows to the same values.
  * **Row-level rollback, no full restore needed.** `--execute` writes a rollback
    manifest naming EXACTLY the rows it touched, with prior values for updates.
    `--rollback FILE` reverses precisely those rows and nothing else — a
    `pg_dump` restore stays the last resort, not the only option.

    python promote_translations.py artifact.json --execute        # writes rollback_<ts>.json
    python promote_translations.py --rollback rollback_<ts>.json  # dry run of the reversal
    python promote_translations.py --rollback rollback_<ts>.json --execute
"""
import argparse
import hashlib
import json
import sys
from collections import Counter

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseTranslation, Framework, LessonSection, LessonSectionTranslation, SectionType, Technology


def _sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def do_rollback(path: str, execute: bool) -> int:
    """Reverse EXACTLY the rows a previous --execute touched.

    Inserts are deleted; updates are restored to their captured prior values.
    Rows the promotion never touched are not referenced here at all, so this
    cannot disturb unrelated production data."""
    with open(path, encoding="utf-8") as fh:
        man = json.load(fh)
    db = SessionLocal()
    counts = Counter()
    MODELS = {"section": LessonSectionTranslation, "exercise": ExerciseTranslation}
    for entry in man["rows"]:
        Model = MODELS[entry["kind"]]
        row = db.query(Model).filter(Model.id == entry["row_id"]).first()
        if not row:
            counts[f"{entry['kind']}_already_gone"] += 1
            continue
        if entry["action"] == "insert":
            counts[f"{entry['kind']}_delete"] += 1
            if execute:
                db.delete(row)
        else:
            counts[f"{entry['kind']}_restore"] += 1
            if execute:
                for field, value in entry["prior"].items():
                    setattr(row, field, value)
                db.add(row)
    print("=" * 72)
    print("ROLLBACK DRY RUN — nothing written" if not execute else "ROLLBACK — writing")
    print("=" * 72)
    for k in sorted(counts):
        print(f"  {k:<34} {counts[k]:>6}")
    if execute:
        db.commit(); print("\nROLLBACK COMMITTED.")
    else:
        db.rollback(); print("\n(re-run with --execute to actually roll back)")
    db.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("artifact", nargs="?")
    ap.add_argument("--execute", action="store_true",
                    help="actually write. Omit for a dry run.")
    ap.add_argument("--rollback", metavar="FILE",
                    help="reverse a previous --execute using its rollback manifest")
    ap.add_argument("--rollback-out", metavar="FILE",
                    help="where to write the rollback manifest (default: rollback_<artifact>.json)")
    args = ap.parse_args()

    if args.rollback:
        return do_rollback(args.rollback, args.execute)
    if not args.artifact:
        ap.error("artifact is required unless --rollback is used")

    with open(args.artifact, encoding="utf-8") as fh:
        # tolerate the trailing human-readable line the exporter prints to stdout
        raw = fh.read()
        data = json.loads(raw[: raw.rindex("}") + 1])

    language = data["language"]
    db = SessionLocal()
    counts = Counter()
    problems = []
    rollback_rows = []   # exactly what --execute touched, for row-level reversal

    for L in data["lessons"]:
        lesson = (
            db.query(ContentItem)
            .join(Framework, ContentItem.framework_id == Framework.id)
            .join(Domain, Framework.domain_id == Domain.id)
            .join(Technology, Domain.technology_id == Technology.id)
            .filter(
                Technology.slug == L["technology_slug"],
                Framework.slug == L["framework_slug"],
                ContentItem.slug == L["lesson_slug"],
            )
            .first()
        )
        if not lesson:
            counts["lesson_missing_in_target"] += 1
            problems.append(f"LESSON MISSING: {L['technology_slug']}/{L['framework_slug']}/{L['lesson_slug']}")
            continue
        if lesson.status != ContentStatus.published:
            counts["lesson_not_published_in_target"] += 1
            problems.append(f"LESSON NOT PUBLISHED IN TARGET: {L['lesson_slug']}")
            continue
        counts["lessons_matched"] += 1

        # ---- sections ----
        for S in L["sections"]:
            sec = (
                db.query(LessonSection)
                .filter(LessonSection.lesson_id == lesson.id,
                        LessonSection.section_type == SectionType(S["section_type"]))
                .first()
            )
            if not sec:
                counts["section_missing"] += 1
                problems.append(f"SECTION MISSING: {L['lesson_slug']}/{S['section_type']}")
                continue
            if _sha(sec.content) != S["english_sha256"]:
                counts["section_english_drift"] += 1
                problems.append(
                    f"ENGLISH DRIFT (skipped): {L['lesson_slug']}/{S['section_type']} "
                    f"— target English differs from what was translated"
                )
                continue
            existing = (
                db.query(LessonSectionTranslation)
                .filter(LessonSectionTranslation.section_id == sec.id,
                        LessonSectionTranslation.language == language)
                .first()
            )
            if existing:
                if existing.content == S["content"] and existing.status == "published":
                    counts["section_already_current"] += 1
                    continue
                counts["section_update"] += 1
                if args.execute:
                    rollback_rows.append({
                        "kind": "section", "row_id": str(existing.id), "action": "update",
                        "lesson_slug": L["lesson_slug"], "key": S["section_type"],
                        "prior": {"content": existing.content, "status": existing.status,
                                  "source_version": existing.source_version},
                    })
                    existing.content = S["content"]
                    existing.status = "published"
                    existing.source_version = lesson.version
                    db.add(existing)
            else:
                counts["section_insert"] += 1
                if args.execute:
                    row = LessonSectionTranslation(
                        section_id=sec.id, language=language, content=S["content"],
                        status="published", source_version=lesson.version,
                    )
                    db.add(row)
                    db.flush()   # need the generated id for the rollback manifest
                    rollback_rows.append({
                        "kind": "section", "row_id": str(row.id), "action": "insert",
                        "lesson_slug": L["lesson_slug"], "key": S["section_type"], "prior": None,
                    })

        # ---- exercises ----
        for E in L["exercises"]:
            ex = (
                db.query(Exercise)
                .filter(Exercise.lesson_id == lesson.id, Exercise.slot_key == E["slot_key"])
                .first()
            )
            if not ex:
                counts["exercise_missing"] += 1
                problems.append(f"EXERCISE MISSING: {L['lesson_slug']}/{E['slot_key']}")
                continue
            # The answer is the scoring identity — if it differs, the translated options
            # may not line up with the target's correct_option_index. Refuse.
            if _sha(ex.answer) != E["english_answer_sha256"]:
                counts["exercise_answer_drift"] += 1
                problems.append(f"ANSWER DRIFT (skipped): {L['lesson_slug']}/{E['slot_key']}")
                continue
            if _sha(ex.question) != E["english_question_sha256"]:
                counts["exercise_question_drift"] += 1
                problems.append(f"QUESTION DRIFT (skipped): {L['lesson_slug']}/{E['slot_key']}")
                continue
            opts_json = json.dumps(E["options"]) if E["options"] is not None else None
            existing = (
                db.query(ExerciseTranslation)
                .filter(ExerciseTranslation.exercise_id == ex.id,
                        ExerciseTranslation.language == language)
                .first()
            )
            if existing:
                if (existing.question == E["question"] and existing.options == opts_json
                        and existing.status == "published"):
                    counts["exercise_already_current"] += 1
                    continue
                counts["exercise_update"] += 1
                if args.execute:
                    rollback_rows.append({
                        "kind": "exercise", "row_id": str(existing.id), "action": "update",
                        "lesson_slug": L["lesson_slug"], "key": E["slot_key"],
                        "prior": {"question": existing.question, "options": existing.options,
                                  "solution": existing.solution, "status": existing.status,
                                  "source_version": existing.source_version},
                    })
                    existing.question = E["question"]
                    existing.options = opts_json
                    existing.solution = E["solution"]
                    existing.status = "published"
                    existing.source_version = lesson.version
                    db.add(existing)
            else:
                counts["exercise_insert"] += 1
                if args.execute:
                    row = ExerciseTranslation(
                        exercise_id=ex.id, language=language, question=E["question"],
                        options=opts_json, solution=E["solution"],
                        status="published", source_version=lesson.version,
                    )
                    db.add(row)
                    db.flush()
                    rollback_rows.append({
                        "kind": "exercise", "row_id": str(row.id), "action": "insert",
                        "lesson_slug": L["lesson_slug"], "key": E["slot_key"], "prior": None,
                    })

    print("=" * 72)
    print("DRY RUN — nothing was written" if not args.execute else "EXECUTING — writing changes")
    print("=" * 72)
    for k in sorted(counts):
        print(f"  {k:<34} {counts[k]:>6}")
    blocking = sum(counts[k] for k in counts if
                   k.endswith("_missing") or k.endswith("_drift")
                   or k in ("lesson_missing_in_target", "lesson_not_published_in_target"))
    print(f"\n  {'BLOCKING PROBLEMS':<34} {blocking:>6}")
    if problems:
        print("\nProblems (first 40):")
        for p in problems[:40]:
            print("   -", p)
        if len(problems) > 40:
            print(f"   ... and {len(problems) - 40} more")

    if args.execute:
        if blocking:
            db.rollback()
            print("\nABORTED: blocking problems present — nothing committed.")
            return 1
        # Write the rollback manifest BEFORE commit. If writing it fails we abort
        # rather than commit changes we could not describe how to reverse.
        out_path = args.rollback_out or f"rollback_{language}.json"
        try:
            with open(out_path, "w", encoding="utf-8") as fh:
                json.dump({"language": language, "rows": rollback_rows}, fh,
                          ensure_ascii=False, indent=1)
        except Exception as exc:
            db.rollback()
            print(f"\nABORTED: could not write rollback manifest ({exc}) — nothing committed.")
            return 1
        db.commit()
        print(f"\nCOMMITTED. Rollback manifest: {out_path} ({len(rollback_rows)} rows)")
        print(f"  reverse with: python -m app.scripts.promote_translations --rollback {out_path} --execute")
    else:
        db.rollback()
        print("\n(dry run complete — re-run with --execute only after a pg_dump)")
    db.close()
    return 0 if blocking == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
