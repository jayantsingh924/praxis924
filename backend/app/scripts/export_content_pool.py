# Praxis924 — export a technology's frozen curriculum to the canonical content_pool.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# This is the FAITHFUL, lossless pool (ADR 0015) — distinct from pool_service's lossy,
# human-readable DevPedia Markdown export. It captures everything a rebuild needs and that
# the Markdown pool drops: exercise `slot_key` (ADR 0010), exercise `solution`, lesson
# `exclusions` (ADR 0013), and section `score`. Business identity is the SLUG at every level,
# never the UUID — so the same pool imports cleanly into any database.
#
# Layout: content_pool/<tech-slug>/<domain-slug>/{manifest,learning-paths,lessons,sections,
# exercises}.json
#
# Usage: python -m app.scripts.export_content_pool <technology_slug> <domain_slug> [out_root]

import ast
import json
import os
import sys

from app.core.database import SessionLocal
from app.models.content import (
    ContentItem, Domain, Exercise, Framework, LessonSection, Technology,
)
from app.services.content_generation import _parse_exclusions

# v2: sections/exercises are nested by path slug THEN lesson slug, because a lesson slug is
# unique only WITHIN a framework — two paths in one domain can share a lesson slug (e.g. both
# ending with "Evolving playground.js"), which the flat v1 keying silently dropped. import_content_pool
# reads both v1 (flat) and v2 (nested).
SCHEMA_VERSION = 2
_SECTION_ORDER = ["main_explanation", "practical_explanation", "key_principles", "summary"]


def _parse_options(raw):
    """Options are normally a JSON string, but some older rows stored a Python-repr
    (single quotes). Normalise to a clean list so one bad row can't crash the whole export;
    the pool then holds valid JSON that round-trips faithfully."""
    if not raw:
        return []
    try:
        return json.loads(raw)
    except Exception:
        try:
            v = ast.literal_eval(raw)
            return v if isinstance(v, list) else []
        except Exception:
            return []


def _objective_from_raw(raw: str) -> str:
    for line in (raw or "").splitlines():
        if line.lower().startswith("objective:"):
            return line.split(":", 1)[1].strip()
    return ""


def export(tech_slug: str, domain_slug: str, out_root: str = "/app/content_pool") -> dict:
    db = SessionLocal()
    try:
        tech = db.query(Technology).filter(Technology.slug == tech_slug, Technology.deleted_at.is_(None)).first()
        if not tech:
            raise SystemExit(f"technology '{tech_slug}' not found")
        domain = db.query(Domain).filter(
            Domain.slug == domain_slug, Domain.technology_id == tech.id, Domain.deleted_at.is_(None)
        ).first()
        if not domain:
            raise SystemExit(f"domain '{domain_slug}' not found under {tech_slug}")

        frameworks = db.query(Framework).filter(
            Framework.domain_id == domain.id, Framework.deleted_at.is_(None)
        ).order_by(Framework.order_index).all()

        paths, lessons_by_path, sections_by_lesson, exercises_by_lesson = [], {}, {}, {}
        n_lessons = n_sections = n_exercises = 0

        for fw in frameworks:
            paths.append({
                "slug": fw.slug, "name": fw.name, "description": fw.description or "",
                "learning_outcome": fw.learning_outcome or "",
                "learning_level": getattr(fw.learning_level, "value", fw.learning_level),
                "difficulty": fw.difficulty, "path_type": fw.path_type,
                "estimated_duration": fw.estimated_duration,
                "order_index": fw.order_index, "display_order": fw.display_order, "icon": fw.icon,
            })
            items = db.query(ContentItem).filter(
                ContentItem.framework_id == fw.id, ContentItem.deleted_at.is_(None)
            ).order_by(ContentItem.order_index).all()

            lessons_by_path[fw.slug] = []
            sections_by_lesson[fw.slug] = {}   # v2: nested by path -> lesson (see SCHEMA_VERSION note)
            exercises_by_lesson[fw.slug] = {}
            for l in items:
                n_lessons += 1
                lessons_by_path[fw.slug].append({
                    "slug": l.slug, "title": l.title, "topic": l.topic or "",
                    "level": getattr(l.level, "value", l.level),
                    "objective": _objective_from_raw(l.raw_content),
                    "exclusions": _parse_exclusions(l.raw_content or ""),
                    "order_index": l.order_index,
                })
                secs = db.query(LessonSection).filter(
                    LessonSection.lesson_id == l.id
                ).order_by(LessonSection.order_index).all()
                sections_by_lesson[fw.slug][l.slug] = [{
                    "section_type": s.section_type.value, "order_index": s.order_index,
                    "content": s.content, "score": s.score, "rounds": s.rounds,
                } for s in secs]
                n_sections += len(secs)

                exs = db.query(Exercise).filter(
                    Exercise.lesson_id == l.id
                ).order_by(Exercise.order_index).all()
                exercises_by_lesson[fw.slug][l.slug] = [{
                    "slot_key": e.slot_key, "exercise_type": e.exercise_type.value,
                    "order_index": e.order_index, "question": e.question,
                    "options": _parse_options(e.options),
                    "answer": e.answer, "solution": e.solution,
                } for e in exs]
                n_exercises += len(exs)

        manifest = {
            "schema_version": SCHEMA_VERSION,
            "technology": {"slug": tech.slug, "name": tech.name, "description": tech.description or "", "icon": tech.icon},
            "domain": {"slug": domain.slug, "name": domain.name, "kind": getattr(domain.kind, "value", domain.kind),
                       "description": domain.description or ""},
            "counts": {"paths": len(paths), "lessons": n_lessons, "sections": n_sections, "exercises": n_exercises},
        }

        out_dir = os.path.join(out_root, tech_slug, domain_slug)
        os.makedirs(out_dir, exist_ok=True)
        files = {
            "manifest.json": manifest,
            "learning-paths.json": {"paths": paths},
            "lessons.json": lessons_by_path,
            "sections.json": sections_by_lesson,
            "exercises.json": exercises_by_lesson,
        }
        for name, data in files.items():
            with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
        print(f"exported to {out_dir}: {manifest['counts']}")
        return manifest
    finally:
        db.close()


if __name__ == "__main__":
    export(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "/app/content_pool")
