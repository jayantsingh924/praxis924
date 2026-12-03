# Praxis924 — React Skill Graph V1: canonical skills + evidence tagging for React P1–P3.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Implements the RATIFIED React taxonomy (owner-approved 2026-07-27 —
`docs/curriculum/react-skill-taxonomy-draft.md` §7, governed by ADR 0022): **6 canonical
skills**, framework-independent, evidenced by the three React Foundation paths.

    ui-composition ──► ui-state-management ──► form-input-handling
            │                   │
            ▼                   ▼
    declarative-rendering   effect-synchronization ──► async-ui-integration

Canonical skills are GLOBAL (`framework_id IS NULL`); only their *evidence* (which lessons
teach them, which exercises assess them) is framework-specific. When Vue/Angular/React
Native arrive, their lessons attach to these SAME nodes (INV-SK1) — mastery transfers.
Unlike the FastAPI seed, React spans THREE Framework rows (one per path), so the mapping
is keyed per framework slug and `seed()` iterates all three.

Idempotent. Hand-authored (drafted → adversarial review → product-owner-ratified), NOT an
extractor. The tail also re-derives challenge attribution platform-wide. Run against a DB
holding the React P1–P3 content:

    uv run python -m app.scripts.seed_react_skills
"""
from typing import Dict

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, Exercise, Framework
from app.domains.learning.models.skill import SkillNode
from app.domains.learning.repositories.skill_repository import skill_repository
from app.scripts.seed_rest_api_skills import backfill_challenge_skills

FRAMEWORK_SLUGS = (
    "components-and-rendering",
    "state-forms-and-lifting-state",
    "effects-and-data-fetching",
)

# (slug, name, description, order_index) — the transferable competencies (ADR 0022-gated:
# Transfer / Decade / Evidence / Teaching). order_index 10+ keeps the frontend set grouped
# after the REST set (0-4) in ordered listings.
CANONICAL = [
    ("ui-composition", "UI Composition",
     "Decompose an interface into reusable components and compose them, passing data down explicit interfaces.", 10),
    ("declarative-rendering", "Declarative Rendering",
     "Render UI as a function of data: lists with stable identity, conditional and derived output.", 11),
    ("ui-state-management", "UI State Management",
     "Own mutable UI state in the right place: local state, updates, lifting shared state to a single source of truth.", 12),
    ("form-input-handling", "Form Input Handling",
     "Capture user input through form elements into state and validate/submit it predictably.", 13),
    ("effect-synchronization", "Effect Synchronization",
     "Synchronize a component with systems outside the render cycle: effect lifecycle, honest dependencies, cleanup.", 14),
    ("async-ui-integration", "Async UI Integration",
     "Integrate remote/async data into UI with mutually exclusive loading/error/success states.", 15),
]

# Prerequisite DAG (ratified §3/§7). (skill, prerequisite)
EDGES = [
    ("ui-state-management", "ui-composition"),
    ("declarative-rendering", "ui-composition"),
    ("form-input-handling", "ui-state-management"),
    ("effect-synchronization", "ui-state-management"),
    ("async-ui-integration", "effect-synchronization"),
]

# framework slug → {lesson slug → canonical skills it TEACHES} (content_item_skills; §4).
# Capstones carry both integrated skills (INV-SK2).
LESSON_SKILLS: Dict[str, Dict[str, list]] = {
    "components-and-rendering": {
        "your-first-component": ["ui-composition"],
        "props": ["ui-composition"],
        "component-composition": ["ui-composition"],
        "state": ["ui-state-management"],
        "rendering-lists": ["declarative-rendering"],
        "evolving-component-tree": ["ui-composition", "declarative-rendering"],
    },
    "state-forms-and-lifting-state": {
        "state-that-changes": ["ui-state-management"],
        "controlled-inputs": ["form-input-handling"],
        "building-a-form": ["form-input-handling"],
        "lifting-state-up": ["ui-state-management"],
        "conditional-derived-rendering": ["declarative-rendering"],
        "the-interactive-component-tree": ["ui-state-management", "form-input-handling"],
    },
    "effects-and-data-fetching": {
        "what-effects-are-for": ["effect-synchronization"],
        "the-dependency-array": ["effect-synchronization"],
        "cleanup": ["effect-synchronization"],
        "fetching-data": ["async-ui-integration"],
        "loading-error-states": ["async-ui-integration"],
        "the-connected-component-tree": ["effect-synchronization", "async-ui-integration"],
    },
}

# framework slug → {lesson slug → the ONE canonical skill its exercises ASSESS
# (exercises.skill_id; §5 — capstone assessed edge = demonstrated competency, ADR 0022 §5)}.
LESSON_PRIMARY: Dict[str, Dict[str, str]] = {
    "components-and-rendering": {
        "your-first-component": "ui-composition",
        "props": "ui-composition",
        "component-composition": "ui-composition",
        "state": "ui-state-management",
        "rendering-lists": "declarative-rendering",
        "evolving-component-tree": "ui-composition",
    },
    "state-forms-and-lifting-state": {
        "state-that-changes": "ui-state-management",
        "controlled-inputs": "form-input-handling",
        "building-a-form": "form-input-handling",
        "lifting-state-up": "ui-state-management",
        "conditional-derived-rendering": "declarative-rendering",
        "the-interactive-component-tree": "ui-state-management",
    },
    "effects-and-data-fetching": {
        "what-effects-are-for": "effect-synchronization",
        "the-dependency-array": "effect-synchronization",
        "cleanup": "effect-synchronization",
        "fetching-data": "async-ui-integration",
        "loading-error-states": "async-ui-integration",
        "the-connected-component-tree": "async-ui-integration",
    },
}


def seed(db: Session) -> Dict[str, SkillNode]:
    """Idempotently seed the 6 canonical skills + DAG + all three frameworks' evidence.
    Returns {slug: SkillNode}. Tolerates partially-imported content (skips absent
    lessons/frameworks), so dev DBs at any content state seed safely."""
    nodes: Dict[str, SkillNode] = {}
    for slug, name, desc, order_index in CANONICAL:
        nodes[slug] = skill_repository.upsert_canonical_skill(
            db, name=name, slug=slug, description=desc, order_index=order_index,
        )
    for skill_slug, prereq_slug in EDGES:
        skill_repository.add_prerequisite(
            db, skill_id=nodes[skill_slug].id, prerequisite_id=nodes[prereq_slug].id,
        )

    for fw_slug in FRAMEWORK_SLUGS:
        framework = db.query(Framework).filter(Framework.slug == fw_slug).first()
        if framework is None:
            continue
        lessons_by_slug = {
            l.slug: l for l in db.query(ContentItem).filter(ContentItem.framework_id == framework.id).all()
        }
        for lesson_slug, skill_slugs in LESSON_SKILLS[fw_slug].items():
            lesson = lessons_by_slug.get(lesson_slug)
            if lesson is None:
                continue
            for ss in skill_slugs:
                skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=nodes[ss].id)
            target = nodes[LESSON_PRIMARY[fw_slug][lesson_slug]].id
            for ex in db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all():
                skill_repository.set_exercise_skill(db, ex, target)
    return nodes


def main() -> None:  # pragma: no cover - CLI entry
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        nodes = seed(db)
        for fw_slug in FRAMEWORK_SLUGS:
            framework = db.query(Framework).filter(Framework.slug == fw_slug).first()
            if framework is None:
                print(f"{fw_slug}: framework not found — skipped")
                continue
            tagged = db.query(Exercise).filter(Exercise.skill_id.isnot(None), Exercise.lesson_id.in_(
                db.query(ContentItem.id).filter(ContentItem.framework_id == framework.id)
            )).count()
            print(f"{fw_slug}: {tagged} exercises tagged")
        print(f"Seeded {len(nodes)} canonical skills (React Skill Graph V1).")
        attributed, total = backfill_challenge_skills(db)
        pct = (100.0 * attributed / total) if total else 0.0
        print(f"Challenge attribution: {attributed}/{total} lesson_challenges tagged ({pct:.1f}%).")
    finally:
        db.close()


if __name__ == "__main__":  # pragma: no cover
    main()
