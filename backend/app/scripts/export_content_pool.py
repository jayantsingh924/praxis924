# Praxis924 — export a technology's frozen curriculum to the canonical content_pool.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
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

import json
import os
import sys

from app.core.database import SessionLocal
from app.domains.curriculum.models.content import ContentItem, Domain, Framework, Technology
from app.domains.curriculum.services.content_serialization import serialize_db_lesson

# v2: sections/exercises are nested by path slug THEN lesson slug, because a lesson slug is
# unique only WITHIN a framework — two paths in one domain can share a lesson slug (e.g. both
# ending with "Evolving playground.js"), which the flat v1 keying silently dropped. import_content_pool
# reads both v1 (flat) and v2 (nested).
SCHEMA_VERSION = 2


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
        ).order_by(Framework.order_index, Framework.slug).all()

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
            ).order_by(ContentItem.order_index, ContentItem.slug).all()

            lessons_by_path[fw.slug] = []
            sections_by_lesson[fw.slug] = {}   # v2: nested by path -> lesson (see SCHEMA_VERSION note)
            exercises_by_lesson[fw.slug] = {}
            for l in items:
                # Single source of truth for a lesson's faithful form — shared with the CCSS
                # Diff Engine so pool-side and DB-side can never diverge (ADR 0016).
                ld, secs, exs = serialize_db_lesson(db, l)
                n_lessons += 1
                lessons_by_path[fw.slug].append(ld)
                sections_by_lesson[fw.slug][l.slug] = secs
                exercises_by_lesson[fw.slug][l.slug] = exs
                n_sections += len(secs)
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
            with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
        # fix-first-learner-onboarding 2.1: the skills this domain uses (and their
        # prerequisites) go to the technology's skills.json, merged with other domains'.
        used = {slug for ls in lessons_by_path.values() for ld in ls for slug in ld.get("skills") or []}
        used |= {e["skill"] for by_lesson in exercises_by_lesson.values()
                 for exs in by_lesson.values() for e in exs if e.get("skill")}
        if used:
            from app.domains.curriculum.services.pool_skills import write_skills_file
            write_skills_file(db, os.path.join(out_root, tech_slug), used)
        print(f"exported to {out_dir}: {manifest['counts']}, skills used: {len(used)}")
        return manifest
    finally:
        db.close()


if __name__ == "__main__":
    export(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "/app/content_pool")
