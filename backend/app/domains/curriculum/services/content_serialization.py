# Praxis924 — canonical per-lesson serialization: the CCSS core primitive (ADR 0016).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# The ONE place a lesson's content is turned into its faithful form (the fields the canonical
# pool stores, ADR 0015). Shared by:
#   - export_content_pool (writes the pool),
#   - the CCSS Diff Engine (services/content_sync.py),
# so the pool-side and DB-side representations — and therefore their hashes — can NEVER diverge.
# (Future consolidation: import + validation + conflict detection consume the same serializer,
# eventually behind a single CanonicalSerializer facade — deferred, ADR 0016.)

import ast
import json

from app.domains.curriculum.models.content import Exercise, LessonSection
from app.domains.curriculum.services.content_generation import _parse_exclusions
from app.domains.curriculum.services.pool_skills import exercise_skill_slug, lesson_skill_slugs


def parse_options(raw):
    """Options are normally a JSON string; a few old rows are a Python-repr (single quotes).
    Normalise to a list so JSON-vs-repr never shows as a difference and one bad row can't
    crash a traversal."""
    if not raw:
        return []
    if isinstance(raw, list):   # defense: a writer that stored the list itself
        return raw
    try:
        return json.loads(raw)
    except Exception:
        try:
            v = ast.literal_eval(raw)
            return v if isinstance(v, list) else []
        except Exception:
            return []


def objective_from_raw(raw: str) -> str:
    for line in (raw or "").splitlines():
        if line.lower().startswith("objective:"):
            return line.split(":", 1)[1].strip()
    return ""


def serialize_db_lesson(db, lesson) -> tuple[dict, list, list]:
    """(lesson_dict, sections, exercises) — the canonical faithful form of a DB lesson,
    identical in shape to what the pool stores. The single source of truth for what a lesson's
    content *is*; feed it to `content_hash.canonical_lesson_hash`."""
    lesson_dict = {
        "slug": lesson.slug, "title": lesson.title, "topic": lesson.topic or "",
        "level": getattr(lesson.level, "value", lesson.level),
        "objective": objective_from_raw(lesson.raw_content),
        "exclusions": _parse_exclusions(lesson.raw_content or ""),
        "order_index": lesson.order_index,
        # fix-first-learner-onboarding 2.1: the pool carries the lesson's canonical skill tags.
        # Deliberately NOT in content_hash._LESSON_FIELDS: tags are metadata, and hashing them
        # would show every untagged pool lesson as drifted content.
        "skills": lesson_skill_slugs(db, lesson.id),
    }
    secs = db.query(LessonSection).filter(
        LessonSection.lesson_id == lesson.id
    ).order_by(LessonSection.order_index).all()
    sections = [{
        "section_type": s.section_type.value, "order_index": s.order_index,
        "content": s.content, "score": s.score, "rounds": s.rounds,
    } for s in secs]
    exs = db.query(Exercise).filter(
        Exercise.lesson_id == lesson.id
    ).order_by(Exercise.order_index).all()
    exercises = [{
        "slot_key": e.slot_key, "exercise_type": e.exercise_type.value,
        "order_index": e.order_index, "question": e.question,
        "options": parse_options(e.options), "answer": e.answer, "solution": e.solution,
        # The skill this exercise measures (what the diagnostic asks about). Not hashed either.
        "skill": exercise_skill_slug(db, e.skill_id),
    } for e in exs]
    return lesson_dict, sections, exercises
