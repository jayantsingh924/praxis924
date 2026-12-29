# Praxis924 — seed the owner-approved canonical skill taxonomy into the database.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Writes `app/curriculum_data/skills/*.yaml` into the skill graph (OpenSpec
fix-first-learner-onboarding, task 1.2):

  1. runs the RATIFIED seeds (`seed_rest_api_skills`, `seed_react_skills`, ADR 0022) first —
     they stay the source of truth for their own nodes, edges and exercise tags;
  2. upserts every taxonomy skill (aliases, status, level, order; name/description except
     for ratified nodes);
  3. adds every prerequisite edge (the repository rejects cycles);
  4. tags every lesson the taxonomy says teaches a skill (additive: admin tags are kept);
  5. gives each still-untagged exercise the skill its lesson teaches, but only when the lesson
     teaches exactly one skill (`skill_taxonomy.assessed_skill`; never a guess, D22), or when
     an owner-authored per-exercise split (`EXERCISE_SPLITS`) names one of the skills that
     lesson teaches. Exercises that already carry a skill are untouched;
  6. re-derives challenge skills (`backfill_challenge_skills`).

Idempotent: a second run reports zero creations. Safe on a partially imported database —
references to content that is not present are reported, never guessed.

    uv run python -m app.scripts.seed_skill_taxonomy
"""
from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.domains.curriculum.models.content import (
    ContentItem, ContentStatus, Domain, Exercise, Framework, Technology,
)
from app.domains.learning.models.skill import ContentItemSkill, SkillEdge
from app.domains.learning.repositories.skill_repository import skill_repository
from app.domains.learning.services import skill_taxonomy
from app.scripts import seed_react_skills, seed_rest_api_skills


def _split_error_handling_logging(question: str) -> str:
    """Owner-authored split (2026-12-27) for the Advanced FastAPI "Error Handling & Logging"
    lesson, which teaches both `error-handling` and `fastapi`. Moving from print statements to
    structured logging is FastAPI application practice; everything else in the lesson (custom
    exception handlers, a consistent JSON error shape, not leaking internals, what to log on an
    internal error) is failure semantics. Deterministic, no LLM — the same approach as the
    ratified seed's `seed_rest_api_skills._split_multi_skill`."""
    q = (question or "").lower()
    if "structured logging" in q or "print statement" in q:
        return "fastapi"
    return "error-handling"


# "<path slug>/<lesson slug>" -> (exercise question -> skill slug), for lessons that teach several
# skills. Without an entry their untagged exercises stay untagged (D22): attempts on them then
# write no skill evidence at all, so the learner's practice never moves the skill.
EXERCISE_SPLITS = {
    "advanced-fastapi-production-patterns/error-handling-logging": _split_error_handling_logging,
}


@dataclass
class SeedReport:
    nodes_created: int = 0
    nodes_updated: int = 0
    edges_added: int = 0
    lesson_tags_added: int = 0
    exercises_tagged: int = 0
    # untagged exercises left alone because their lesson teaches several skills (D22)
    exercises_ambiguous: int = 0
    challenges_attributed: int = 0
    challenges_total: int = 0
    unresolved: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    # technology slug -> (published lessons with >=1 skill, published lessons)
    coverage: dict[str, tuple[int, int]] = field(default_factory=dict)

    @property
    def changed(self) -> bool:
        return any((self.nodes_created, self.nodes_updated, self.edges_added,
                    self.lesson_tags_added, self.exercises_tagged))


def _run_ratified_seeds(db: Session) -> None:
    # Without the FastAPI path its nodes still come from the taxonomy below; only that
    # script's per-exercise split is skipped. The React seed tolerates absent paths itself.
    rest_fw = db.query(Framework).filter(Framework.slug == seed_rest_api_skills.FRAMEWORK_SLUG).first()
    if rest_fw is not None:
        seed_rest_api_skills.seed(db, rest_fw)
    seed_react_skills.seed(db)


def coverage(db: Session, technology_slugs) -> dict[str, tuple[int, int]]:
    """Published, live lessons per technology: (tagged with >=1 skill, total)."""
    out = {}
    tagged_ids = {row[0] for row in db.query(ContentItemSkill.content_item_id).distinct()}
    for slug in sorted(technology_slugs):
        ids = [
            row[0] for row in db.query(ContentItem.id)
            .join(Framework, Framework.id == ContentItem.framework_id)
            .join(Domain, Domain.id == Framework.domain_id)
            .join(Technology, Technology.id == Domain.technology_id)
            .filter(Technology.slug == slug, ContentItem.status == ContentStatus.published,
                    ContentItem.deleted_at.is_(None), Framework.deleted_at.is_(None))
        ]
        out[slug] = (sum(1 for i in ids if i in tagged_ids), len(ids))
    return out


def seed(db: Session, taxonomy: skill_taxonomy.Taxonomy | None = None) -> SeedReport:
    tax = taxonomy or skill_taxonomy.load()
    report = SeedReport()

    _run_ratified_seeds(db)

    nodes = {}
    for s in tax.skills.values():
        node, action = skill_repository.apply_taxonomy_skill(
            db, slug=s.slug, name=s.name, description=s.description, order_index=s.order_index,
            aliases=list(s.aliases), status=s.status, level=s.level, ratified=bool(s.ratified),
        )
        nodes[s.slug] = node
        if action == "created":
            report.nodes_created += 1
        elif action == "updated":
            report.nodes_updated += 1
        if s.ratified and node.name != s.name:
            report.warnings.append(
                f"{s.slug}: database name {node.name!r} differs from ratified {s.name!r} (left as is)")
    db.commit()

    existing_edges = {(a, b) for a, b in db.query(SkillEdge.skill_id, SkillEdge.prerequisite_id)}
    for skill_slug, prereq_slug in tax.edges:
        key = (nodes[skill_slug].id, nodes[prereq_slug].id)
        if key in existing_edges:
            continue
        try:
            skill_repository.add_prerequisite(db, skill_id=key[0], prerequisite_id=key[1])
        except ValidationError as exc:   # a cycle with edges the database already had
            db.rollback()
            report.warnings.append(f"edge {skill_slug} <- {prereq_slug} skipped: {exc}")
            continue
        existing_edges.add(key)
        report.edges_added += 1

    resolution = skill_taxonomy.resolve_lessons(db, tax)
    report.unresolved = resolution.unresolved
    have = {(c, s) for c, s in db.query(ContentItemSkill.content_item_id, ContentItemSkill.skill_id)}
    for item_id, slugs in resolution.lesson_skills.items():
        for slug in slugs:
            if (item_id, nodes[slug].id) not in have:
                db.add(ContentItemSkill(content_item_id=item_id, skill_id=nodes[slug].id))
                report.lesson_tags_added += 1
    db.commit()

    lesson_keys = {
        item_id: f"{fw_slug}/{lesson_slug}" for item_id, fw_slug, lesson_slug in
        db.query(ContentItem.id, Framework.slug, ContentItem.slug)
        .join(Framework, Framework.id == ContentItem.framework_id)
        .filter(ContentItem.id.in_(list(resolution.lesson_skills)))
    } if resolution.lesson_skills else {}
    for item_id, slugs in resolution.lesson_skills.items():
        assessed = skill_taxonomy.assessed_skill(slugs)
        untagged = db.query(Exercise).filter(Exercise.lesson_id == item_id, Exercise.skill_id.is_(None)).all()
        if assessed is None:
            split = EXERCISE_SPLITS.get(lesson_keys.get(item_id, ""))
            for ex in untagged:
                target = split(ex.question) if split else None
                # A split may only name a skill this lesson actually teaches.
                if target in slugs and target in nodes:
                    ex.skill_id = nodes[target].id
                    report.exercises_tagged += 1
                else:
                    report.exercises_ambiguous += 1
            continue
        for ex in untagged:
            ex.skill_id = nodes[assessed].id
            report.exercises_tagged += 1
    db.commit()

    report.challenges_attributed, report.challenges_total = seed_rest_api_skills.backfill_challenge_skills(db)
    report.coverage = coverage(db, tax.technologies)
    return report


def main() -> None:  # pragma: no cover - CLI entry
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        r = seed(db)
        print(f"Skills: {r.nodes_created} created, {r.nodes_updated} updated")
        print(f"Edges added: {r.edges_added}")
        print(f"Lesson tags added: {r.lesson_tags_added}")
        print(f"Exercises tagged: {r.exercises_tagged} "
              f"({r.exercises_ambiguous} left untagged: their lesson teaches several skills)")
        print(f"Challenges attributed: {r.challenges_attributed}/{r.challenges_total}")
        print("Coverage (published lessons tagged / total):")
        for tech, (tagged, total) in r.coverage.items():
            print(f"  {tech}: {tagged}/{total}")
        for line in r.unresolved:
            print(f"  not in this database: {line}")
        for line in r.warnings:
            print(f"  WARNING: {line}")
    finally:
        db.close()


if __name__ == "__main__":  # pragma: no cover
    main()
