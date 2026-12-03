# Praxis924 — un-dormant seed: canonical skill graph for "Building REST APIs with FastAPI".
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The first real skill population (ADR 0018 Amendment 1). Product-owner-locked taxonomy:
**5 canonical skills**, framework-independent, evidenced by this FastAPI path's lessons/exercises.

    input-modeling → http-api-design → response-modeling → error-handling → rest-resource-design

Canonical skills are GLOBAL (`framework_id IS NULL`); only their *evidence* (which lessons teach
them, which exercises assess them) is framework-specific. When Django/ASP.NET arrive, their
lessons attach to these SAME nodes (INV-SK1) — mastery transfers, no new canonical skills.

Idempotent. Hand-authored (drafted → product-owner-approved), NOT the frozen automated extractor.
Run against a DB that already has the path's content imported:

    uv run python -m app.scripts.seed_rest_api_skills
"""
from typing import Dict, Tuple

from sqlalchemy.orm import Session

from app.domains.learning.models.challenge import LessonChallenge
from app.domains.curriculum.models.content import ContentItem, Exercise, Framework
from app.domains.learning.models.skill import SkillNode
from app.domains.learning.repositories.challenge_repository import challenge_repository
from app.domains.learning.repositories.skill_repository import skill_repository

FRAMEWORK_SLUG = "building-rest-apis-with-fastapi"

# (slug, name, description, order_index) — the transferable competencies.
CANONICAL = [
    ("input-modeling", "Input Modeling",
     "Model and validate an incoming request payload into typed, checked data.", 0),
    ("http-api-design", "HTTP API Design",
     "HTTP semantics: methods, status codes, idempotency, resource semantics.", 1),
    ("response-modeling", "Response Modeling",
     "Shape and control the response representation.", 2),
    ("error-handling", "Error Handling",
     "Signal failure conditions with correct, predictable semantics.", 3),
    ("rest-resource-design", "REST Resource Design",
     "Design a coherent REST resource API end to end.", 4),
]

# Linear prerequisite DAG (product-owner-locked). (skill, prerequisite)
EDGES = [
    ("http-api-design", "input-modeling"),
    ("response-modeling", "http-api-design"),
    ("error-handling", "response-modeling"),
    ("rest-resource-design", "error-handling"),
]

# lesson slug → canonical skills it TEACHES (content_item_skills).
LESSON_SKILLS = {
    "request-bodies-with-pydantic": ["input-modeling"],
    "creating-resources-post": ["http-api-design"],
    "updating-resources-put-patch": ["http-api-design", "rest-resource-design"],
    "deleting-resources-delete": ["http-api-design", "rest-resource-design"],
    "validation-response-models-error-handling": ["input-modeling", "response-modeling", "error-handling"],
    "complete-crud-api-review": ["rest-resource-design"],   # capstone = evidence (INV-SK2)
}

# lesson slug → the canonical skill its exercises ASSESS (exercises.skill_id). The multi-skill
# lesson (validation/response/errors) is split per-exercise by question keyword instead.
LESSON_PRIMARY = {
    "request-bodies-with-pydantic": "input-modeling",
    "creating-resources-post": "http-api-design",
    "updating-resources-put-patch": "http-api-design",
    "deleting-resources-delete": "http-api-design",
    "complete-crud-api-review": "rest-resource-design",
}
_MULTI_LESSON = "validation-response-models-error-handling"


def _split_multi_skill(question: str) -> str:
    """Assign one exercise of the validation/response/error lesson to a single canonical skill
    by what its question is actually about (deterministic; no LLM)."""
    q = (question or "").lower()
    if any(k in q for k in ("response_model", "response model", "serializ", "output shape", "response shape")):
        return "response-modeling"
    if any(k in q for k in ("httpexception", "404", "422", "error", "exception", "status code", "raise")):
        return "error-handling"
    return "input-modeling"   # validation / field constraints default


def seed(db: Session, framework: Framework) -> Dict[str, SkillNode]:
    """Idempotently seed the 5 canonical skills + DAG + this framework's evidence. Returns
    {slug: SkillNode}. Tolerates partially-imported content (skips lessons not present)."""
    nodes: Dict[str, SkillNode] = {}
    for slug, name, desc, order_index in CANONICAL:
        nodes[slug] = skill_repository.upsert_canonical_skill(
            db, name=name, slug=slug, description=desc, order_index=order_index,
        )
    for skill_slug, prereq_slug in EDGES:
        skill_repository.add_prerequisite(
            db, skill_id=nodes[skill_slug].id, prerequisite_id=nodes[prereq_slug].id,
        )

    lessons_by_slug = {
        l.slug: l for l in db.query(ContentItem).filter(ContentItem.framework_id == framework.id).all()
    }
    for lesson_slug, skill_slugs in LESSON_SKILLS.items():
        lesson = lessons_by_slug.get(lesson_slug)
        if lesson is None:
            continue
        for ss in skill_slugs:
            skill_repository.tag_lesson_skill(db, content_item_id=lesson.id, skill_id=nodes[ss].id)
        for ex in db.query(Exercise).filter(Exercise.lesson_id == lesson.id).all():
            target = (
                _split_multi_skill(ex.question) if lesson_slug == _MULTI_LESSON
                else LESSON_PRIMARY[lesson_slug]
            )
            skill_repository.set_exercise_skill(db, ex, nodes[target].id)
    return nodes


def backfill_challenge_skills(db: Session) -> Tuple[int, int]:
    """Backfill `lesson_challenges.skill_id` platform-wide using the same derivation
    `challenge_repository.create_many` applies to new rows (modal assessed exercise skill —
    OpenSpec add-challenge-skill-evidence D2). Idempotent: re-running re-derives the same
    values; a lesson with no skill-tagged exercises resolves to None and its challenges stay
    untagged, emitting no evidence (INV-F / D22). Returns (attributed, total challenges)."""
    lesson_ids = [lid for (lid,) in db.query(LessonChallenge.lesson_id).distinct().all()]
    attributed = total = 0
    for lesson_id in lesson_ids:
        skill_id = challenge_repository.resolve_lesson_skill(db, lesson_id)
        rows = db.query(LessonChallenge).filter(LessonChallenge.lesson_id == lesson_id).all()
        for row in rows:
            row.skill_id = skill_id
            total += 1
            if skill_id is not None:
                attributed += 1
    db.commit()
    return attributed, total


def main() -> None:  # pragma: no cover - CLI entry
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        framework = db.query(Framework).filter(Framework.slug == FRAMEWORK_SLUG).first()
        if framework is None:
            raise SystemExit(
                f"Framework '{FRAMEWORK_SLUG}' not found — import the FastAPI content pool first."
            )
        nodes = seed(db, framework)
        tagged = db.query(Exercise).filter(Exercise.skill_id.isnot(None), Exercise.lesson_id.in_(
            db.query(ContentItem.id).filter(ContentItem.framework_id == framework.id)
        )).count()
        print(f"Seeded {len(nodes)} canonical skills; {tagged} exercises tagged for '{FRAMEWORK_SLUG}'.")
        attributed, total = backfill_challenge_skills(db)
        pct = (100.0 * attributed / total) if total else 0.0
        print(f"Challenge attribution: {attributed}/{total} lesson_challenges tagged ({pct:.1f}%).")
    finally:
        db.close()


if __name__ == "__main__":  # pragma: no cover
    main()
