# Praxis924 — rebuild/update the database from the canonical content_pool (ADR 0015).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The faithful inverse of export_content_pool: reads the lossless slug-keyed JSON and upserts
# it into a database, preserving the fields the Markdown pool would drop — exercise slot_key
# (ADR 0010), solution, lesson exclusions (ADR 0013), section score.
#
# UPSERT by BUSINESS KEY at every level (slug, and slot_key for exercises), never by UUID — so
# importing is idempotent and the same pool rebuilds any database, empty or existing:
#   technology.slug -> domain.slug -> framework.slug -> lesson.slug -> (section_type | slot_key)
#
# Usage: python -m app.scripts.import_content_pool <pool_dir> [--status draft|published]
#   where pool_dir = content_pool/<tech-slug>/<domain-slug>

import argparse
import json
import os

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, ContentStatus, Domain, Exercise, ExerciseType, Framework, GenerationStatus, LearningLevel, LessonLevel, LessonSection, SectionType, Technology


class PoolFormatError(Exception):
    """A pool file/entry is malformed — missing key, invalid JSON, or unreadable file.

    A plain script exception (not an `AppException` subclass — this is a CLI/CI tool, never a
    FastAPI route), raised instead of letting a raw `KeyError`/`json.JSONDecodeError` propagate.
    CI still correctly fails on either (non-zero exit either way, per harden-forward-content-
    promotion design D12); this only makes WHICH file/key failed legible instead of a bare
    traceback. Well-formed input is byte-for-byte unaffected — this only fires on what would
    otherwise have crashed."""


def _load(pool_dir: str, name: str):
    path = os.path.join(pool_dir, name)
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise PoolFormatError(f"missing pool file: {path}") from None
    except json.JSONDecodeError as exc:
        raise PoolFormatError(f"invalid JSON in {path}: {exc}") from exc


def _raw_content(path_name: str, lesson: dict) -> str:
    """Reconstruct the generator seed exactly as apply-lesson-plan wrote it, so a rebuilt
    lesson regenerates/fills identically (exclusions are parsed back out of this)."""
    return (
        f"path: {path_name}\nlesson: {lesson['title']}\n"
        f"topic: {lesson.get('topic') or ''}\nobjective: {lesson.get('objective') or ''}\n"
        f"exclusions: {', '.join(lesson.get('exclusions') or [])}"
    )


def import_content_pool(db, pool_dir: str, *, status: str = "published", only_lessons=None) -> dict:
    """`only_lessons` (a set of (path_slug, lesson_slug)) limits the import to those lessons —
    the parent tech/domain/framework are still upserted, but other lessons are skipped. None =
    import everything. Used by CCSS selective pull (ADR 0016)."""
    manifest = _load(pool_dir, "manifest.json")
    paths = _load(pool_dir, "learning-paths.json")["paths"]
    lessons_by_path = _load(pool_dir, "lessons.json")
    sections_by_lesson = _load(pool_dir, "sections.json")
    exercises_by_lesson = _load(pool_dir, "exercises.json")

    # v2 nests sections/exercises by path slug THEN lesson slug (lesson slugs collide across paths);
    # v1 keyed them flat by lesson slug. Read whichever this pool is.
    schema_version = manifest.get("schema_version", 1)

    def _secs_for(path_slug, lesson_slug):
        if schema_version >= 2:
            return sections_by_lesson.get(path_slug, {}).get(lesson_slug, [])
        return sections_by_lesson.get(lesson_slug, [])

    def _exs_for(path_slug, lesson_slug):
        if schema_version >= 2:
            return exercises_by_lesson.get(path_slug, {}).get(lesson_slug, [])
        return exercises_by_lesson.get(lesson_slug, [])

    content_status = ContentStatus(status)
    counts = {"technologies": 0, "domains": 0, "frameworks": 0, "lessons": 0, "sections": 0, "exercises": 0}

    try:
        # 1. Technology (by slug)
        tm = manifest["technology"]
        tech = db.query(Technology).filter(Technology.slug == tm["slug"]).first()
        if not tech:
            tech = Technology(slug=tm["slug"]); db.add(tech); counts["technologies"] += 1
        tech.name = tm["name"]; tech.description = tm.get("description") or ""; tech.icon = tm.get("icon")
        tech.deleted_at = None; tech.is_active = True
        db.flush()

        # 2. Domain (by slug under technology). Top-level (parent NULL) — the pool captures a
        #    single leaf domain today; nested-domain hierarchies would extend the manifest with a
        #    parent path.
        dm = manifest["domain"]
        domain = db.query(Domain).filter(Domain.slug == dm["slug"], Domain.technology_id == tech.id).first()
    except KeyError as exc:
        raise PoolFormatError(f"manifest.json is missing required key {exc}") from exc
    if not domain:
        domain = Domain(slug=dm["slug"], technology_id=tech.id, parent_domain_id=None)
        db.add(domain); counts["domains"] += 1
    domain.name = dm["name"]; domain.kind = dm.get("kind"); domain.description = dm.get("description") or ""
    domain.technology_id = tech.id; domain.deleted_at = None; domain.is_active = True
    db.flush()

    for p in paths:
        try:
            path_slug = p["slug"]
        except KeyError as exc:
            raise PoolFormatError(f"learning-paths.json has a path missing key {exc}") from exc
        try:
            # 3. Framework (by slug under domain)
            fw = db.query(Framework).filter(Framework.slug == path_slug, Framework.domain_id == domain.id).first()
            if not fw:
                fw = Framework(slug=path_slug, domain_id=domain.id); db.add(fw); counts["frameworks"] += 1
            fw.name = p["name"]; fw.description = p.get("description") or ""
            fw.learning_outcome = p.get("learning_outcome") or ""
            # Framework uses LearningLevel (Foundation/Intermediate/Professional), NOT the
            # lesson-level vocabulary — different scales, easy to conflate.
            fw.learning_level = LearningLevel(p["learning_level"]) if p.get("learning_level") else None
            fw.difficulty = p.get("difficulty"); fw.path_type = p.get("path_type")
            fw.estimated_duration = p.get("estimated_duration")
            fw.order_index = p.get("order_index") or 0; fw.display_order = p.get("display_order") or 0
            fw.icon = p.get("icon"); fw.domain_id = domain.id; fw.deleted_at = None; fw.is_active = True
            db.flush()
        except KeyError as exc:
            raise PoolFormatError(f"learning-paths.json entry {path_slug!r} is missing key {exc}") from exc

        for lesson in lessons_by_path.get(path_slug, []):
            lesson_slug = lesson.get("slug", "<missing slug>")
            try:
                if only_lessons is not None and (path_slug, lesson["slug"]) not in only_lessons:
                    continue
                # 4. Lesson (by slug within framework)
                item = db.query(ContentItem).filter(
                    ContentItem.slug == lesson["slug"], ContentItem.framework_id == fw.id
                ).first()
                is_new = item is None
                if not item:
                    item = ContentItem(slug=lesson["slug"], framework_id=fw.id); db.add(item); counts["lessons"] += 1
                item.title = lesson["title"]; item.topic = lesson.get("topic") or ""
                item.level = LessonLevel(lesson["level"]) if lesson.get("level") else LessonLevel.basic
                item.order_index = lesson.get("order_index") or 0
                item.content_format = "text"
                item.raw_content = _raw_content(p["name"], lesson)
                # CCSS Developer Contract §5: sync moves CONTENT, never publication state. A NEW
                # lesson takes the caller's status (default draft); an EXISTING lesson KEEPS its
                # own status, so re-syncing content can never silently unpublish a published lesson.
                if is_new:
                    item.status = content_status
                item.generation_status = GenerationStatus.generated
                item.generation_error = None
                item.framework_id = fw.id; item.deleted_at = None
                db.flush()

                # 5. Sections (by lesson + section_type)
                # A pull overwrites whatever the DB had — including edits made in the admin
                # console. Snapshot first so a sync is as undoable as a regenerate is.
                # (New lessons have nothing to lose; snapshot_lesson skips empty ones.)
                if not is_new:
                    from app.domains.curriculum.services.lesson_revisions import REASON_SYNC_PULL, snapshot_lesson
                    snapshot_lesson(db, item.id, reason=REASON_SYNC_PULL)
                for s in _secs_for(path_slug, lesson["slug"]):
                    st = SectionType(s["section_type"])
                    sec = db.query(LessonSection).filter(
                        LessonSection.lesson_id == item.id, LessonSection.section_type == st
                    ).first()
                    if not sec:
                        sec = LessonSection(lesson_id=item.id, section_type=st); db.add(sec); counts["sections"] += 1
                    sec.content = s.get("content") or ""
                    sec.score = s.get("score")
                    sec.rounds = s.get("rounds") or 0
                    sec.order_index = s.get("order_index") or 0
                db.flush()

                # 6. Exercises (by lesson + slot_key)
                for e in _exs_for(path_slug, lesson["slug"]):
                    ex = db.query(Exercise).filter(
                        Exercise.lesson_id == item.id, Exercise.slot_key == e["slot_key"]
                    ).first()
                    if not ex:
                        ex = Exercise(lesson_id=item.id, slot_key=e["slot_key"]); db.add(ex); counts["exercises"] += 1
                    ex.exercise_type = ExerciseType(e["exercise_type"])
                    ex.question = e.get("question") or ""
                    ex.options = json.dumps(e.get("options") or []) if e.get("options") else None
                    ex.answer = e.get("answer")
                    ex.solution = e.get("solution")
                    ex.order_index = e.get("order_index") or 0
                db.flush()
            except KeyError as exc:
                raise PoolFormatError(
                    f"lesson {lesson_slug!r} in path {path_slug!r} is missing key {exc}"
                ) from exc

    db.commit()
    return counts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pool_dir")
    ap.add_argument("--status", default="published", choices=["draft", "published"])
    args = ap.parse_args()
    db = SessionLocal()
    try:
        print("imported:", import_content_pool(db, args.pool_dir, status=args.status))
    finally:
        db.close()
