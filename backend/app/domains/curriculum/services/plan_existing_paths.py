# Praxis924 — fit a curriculum plan around the learning paths a technology already has.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""A plan must build AROUND existing content, never beside it.

Found on a live console: an admin closed the "AWS Bedrock Fundamentals" gap from Content Gaps,
which created an `AWS` technology holding one path in its default "Core" domain. Planning the
AWS curriculum afterwards could not place that path: the planner was only told domain names,
so it proposed a fresh Bedrock path, and apply created it next to the real one (`aws-bedrock-2`)
while the published lesson stayed stranded in "Core".

The planner is TOLD about existing paths (see `render_existing`), but a prompt is a request,
not a guarantee. `reconcile` is the guarantee, applied to whatever the model returned:
  * a proposed path with an existing path's name IS that path (marked with `existing_id`, so
    apply moves it instead of creating a twin), and is never listed twice;
  * a proposed path whose words overlap an existing one is flagged for the author;
  * an existing path the plan forgot is put back, in its current domain, flagged to be
    placed. Content is never silently dropped from a plan.
"""
from __future__ import annotations

import re
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, Domain, Framework

# Words that say nothing about WHAT a path covers, so they cannot make two paths "the same".
_FILLER = {
    "a", "an", "the", "and", "of", "for", "with", "to", "in", "on", "using",
    "introduction", "intro", "getting", "started", "fundamentals", "basics", "essentials",
    "foundations", "foundation", "core", "advanced", "intermediate", "beginner", "mastering",
    "deep", "dive", "practical", "applied", "working", "building",
}


def norm(name: str | None) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.+#]+", " ", (name or "").lower())).strip()


def _words(name: str, ignore: set[str]) -> set[str]:
    return {w for w in norm(name).split() if w not in _FILLER and w not in ignore}


def existing_paths(db: Session, tech_id: UUID) -> list[dict]:
    """Every live learning path of a technology, with its domain and lesson count."""
    counts = dict(
        db.query(ContentItem.framework_id, func.count(ContentItem.id))
        .filter(ContentItem.deleted_at.is_(None))
        .group_by(ContentItem.framework_id)
        .all()
    )
    rows = (
        db.query(Framework, Domain)
        .join(Domain, Domain.id == Framework.domain_id)
        .filter(Domain.technology_id == tech_id, Domain.deleted_at.is_(None),
                Framework.deleted_at.is_(None))
        .all()
    )
    return [
        {
            "id": fw.id,
            "name": fw.name,
            "domain": domain.name,
            "learning_level": getattr(fw.learning_level, "value", fw.learning_level),
            "lesson_count": counts.get(fw.id, 0),
        }
        for fw, domain in rows
    ]


def render_existing(domain_name: str, paths: list[dict]) -> str:
    """The lines under one existing domain in the planner prompt."""
    return "\n".join(
        f"    - existing path: {p['name']} ({p['learning_level']}, {p['lesson_count']} "
        f"lesson{'' if p['lesson_count'] == 1 else 's'}) — keep this exact name; place it in "
        f"the domain where it belongs, even if that is not '{domain_name}'"
        for p in paths
    )


def reconcile(planned: list[dict], existing: list[dict], *, technology: str = "") -> list[dict]:
    """Mark, de-duplicate and restore existing paths in a planner proposal. Mutates and
    returns `planned`."""
    by_name = {norm(p["name"]): p for p in existing}
    # The technology's own name is in most of its path names ("AWS Bedrock", "AWS Lambda"),
    # so it cannot be what makes two paths the same.
    ignore = set(norm(technology).split())
    placed: set = set()

    for domain in planned:
        kept = []
        for path in domain.get("paths") or []:
            match = by_name.get(norm(path.get("name")))
            if match is not None:
                if match["id"] in placed:
                    continue                      # the same existing path proposed twice
                placed.add(match["id"])
                path.update(
                    name=match["name"], existing_id=match["id"],
                    lesson_count=match["lesson_count"], current_domain=match["domain"],
                    # It exists and holds lessons; a naming lint on it is not actionable here.
                    review_flag=None,
                )
            else:
                words = _words(path.get("name") or "", ignore)
                overlap = next(
                    (p["name"] for p in existing
                     if words and (pw := _words(p["name"], ignore)) and (pw <= words or words <= pw)),
                    None,
                )
                if overlap and not path.get("review_flag"):
                    path["review_flag"] = (
                        f"Overlaps the existing path “{overlap}” — drop this one unless it covers "
                        "something genuinely different."
                    )
            kept.append(path)
        domain["paths"] = kept

    for ex in existing:
        if ex["id"] in placed:
            continue
        home = next((d for d in planned if norm(d.get("name")) == norm(ex["domain"])), None)
        if home is None:
            home = {
                "name": ex["domain"], "kind": "core", "description": None,
                "rationale": "Existing paths the planner did not place. Move each where it belongs.",
                "existing": True, "display_order": len(planned) + 1, "paths": [],
            }
            planned.append(home)
        home["paths"].append({
            "name": ex["name"], "learning_level": ex["learning_level"],
            "existing_id": ex["id"], "lesson_count": ex["lesson_count"], "current_domain": ex["domain"],
            "review_flag": "The planner did not place this existing path — choose its domain.",
        })
    return planned


def needs_roadmap(db: Session, tech_ids: list | None = None) -> dict:
    """tech_id -> True when a technology has content but no structure yet: at most one
    learning path, or every path still parked in the default "Core" domain, and no curriculum
    plan ever approved for it. That is what closing a gap by creating a technology leaves
    behind, and the console flags it so the rest of the roadmap gets planned."""
    from app.domains.curriculum.models.content import CurriculumPlanRun, Technology

    q = db.query(Technology.id).filter(Technology.deleted_at.is_(None))
    if tech_ids is not None:
        q = q.filter(Technology.id.in_(tech_ids or [None]))
    ids = [tid for (tid,) in q.all()]
    planned = {
        tid for (tid,) in db.query(CurriculumPlanRun.technology_id)
        .filter(CurriculumPlanRun.status == "approved", CurriculumPlanRun.technology_id.in_(ids or [None]))
        .distinct()
    }
    total: dict = {}
    outside_core: dict = {}
    for tid, slug, n in (
        db.query(Domain.technology_id, Domain.slug, func.count(Framework.id))
        .join(Framework, Framework.domain_id == Domain.id)
        .filter(Domain.deleted_at.is_(None), Framework.deleted_at.is_(None),
                Domain.technology_id.in_(ids or [None]))
        .group_by(Domain.technology_id, Domain.slug)
        .all()
    ):
        total[tid] = total.get(tid, 0) + n
        if slug != "core":
            outside_core[tid] = outside_core.get(tid, 0) + n
    return {
        tid: tid not in planned and (total.get(tid, 0) <= 1 or not outside_core.get(tid))
        for tid in ids
    }
