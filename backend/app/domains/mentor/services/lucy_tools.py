# Praxis924 — Lucy's tools (read-only, learner-scoped).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Exactly the four tools fixed in design.md Decision 10b — no more, this change:
#   1. curriculum lookup       — resolve/search lessons (backs navigable references)
#   2. error-history query     — the learner's past wrong attempts ("connect to past errors")
#   3. practice-exercise fetch — SELECT an existing exercise to offer (never author one)
#   4. progress lookup         — the learner's current module / learning phase
#
# SECURITY, and the reason for the factory below: the learner is bound into the
# closure, NOT accepted as a tool argument. The model chooses tool arguments — so
# a `user_id` parameter would be an id the LLM could be talked into changing,
# turning prompt injection into cross-learner data access. The tools physically
# cannot read another learner's rows because they never receive an identity to
# read by. (Lucy already folds attacker-controlled text into her prompt; the
# fencing in app/core/prompt_safety.py mitigates that, it does not make it safe to trust.)
#
# Everything here is READ-ONLY: no tool creates, updates or deletes anything.

import logging
from uuid import UUID

from langchain_core.tools import StructuredTool
from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise
from app.domains.learning.models.progress import ExerciseAttempt, LessonProgress
from app.domains.curriculum.services.exercise_revisions import UNAVAILABLE_QUESTION, resolve_attempt_content

logger = logging.getLogger("Praxis924.LucyTools")

# Result caps. A tool's output is re-sent to the provider inside the next prompt,
# so an uncapped list is a tokens-per-minute problem, not just a slow query.
_MAX_SEARCH_RESULTS = 5
_MAX_ERROR_HISTORY = 5
_MAX_ANSWER_CHARS = 200


def _lesson_brief(lesson: ContentItem) -> dict:
    return {
        "id": str(lesson.id),
        "title": lesson.title,
        "topic": lesson.topic or "",
        "url": f"/learn/lessons/{lesson.id}",
    }


def build_tools(db: Session, user) -> list:
    """Build Lucy's tools bound to ONE learner and ONE request session.

    Returns LangChain StructuredTools ready to bind to the graph. The learner is
    captured here, so no tool signature exposes an identity the model could
    change.
    """
    user_id = user.id  # capture now: an ORM instance can be expired by a rollback

    # ---------------------------- 1. curriculum lookup ----------------------------
    def search_curriculum(query: str) -> list:
        """Find published lessons matching a topic or title."""
        q = (query or "").strip()
        if not q:
            return []
        rows = (
            db.query(ContentItem)
            .filter(
                ContentItem.status == ContentStatus.published,
                ContentItem.deleted_at.is_(None),
                ContentItem.title.ilike(f"%{q}%"),
            )
            .limit(_MAX_SEARCH_RESULTS)
            .all()
        )
        return [_lesson_brief(r) for r in rows]

    # ---------------------------- 2. error history ----------------------------
    def recent_mistakes(limit: int = _MAX_ERROR_HISTORY) -> list:
        """The learner's recent incorrect exercise attempts, newest first.

        This is what makes "connect this to your past errors" possible at all —
        before it, the only lookup was a SINGLE attempt by id.
        """
        capped = max(1, min(int(limit or _MAX_ERROR_HISTORY), _MAX_ERROR_HISTORY))
        rows = (
            db.query(ExerciseAttempt)
            .filter(
                ExerciseAttempt.user_id == user_id,      # bound, not an argument
                ExerciseAttempt.is_correct.is_(False),
            )
            .order_by(ExerciseAttempt.created_at.desc())
            .limit(capped)
            .all()
        )
        out = []
        for a in rows:
            # The attempt's own snapshot, NOT the exercise's current content
            # (Stage 3). Reading live content here meant that after a slot was
            # regenerated, Lucy would tell the learner "you got this wrong" while
            # showing a question they had never seen.
            snapshot = resolve_attempt_content(db, a)
            out.append({
                "question": snapshot["question"] if snapshot else UNAVAILABLE_QUESTION,
                "their_answer": (a.answer or "")[:_MAX_ANSWER_CHARS],
                "correct_answer": snapshot["answer"] if snapshot else None,
                "when": a.created_at.isoformat() if a.created_at else None,
            })
        return out

    # ------------------------ 3. practice-exercise fetch ------------------------
    def find_practice_exercise(lesson_id: str = "") -> dict:
        """Select an EXISTING exercise to offer as practice — never authors one.

        Prefers the named lesson, else the learner's current one.
        """
        raw = (lesson_id or "").strip()
        target = None
        if raw:
            # The MODEL supplies this argument, so it can be anything at all. A
            # malformed id must degrade to "no exercise found", never raise.
            try:
                target = UUID(raw)
            except (ValueError, AttributeError, TypeError):
                return {}
        if target is None:
            # GOAL SCOPE (STEP 13, 2026-09-04): this used to be a raw "most recently
            # touched lesson, globally" query — the same "empty learning_track ⇒
            # unscoped across the learner's whole history" bug already fixed 4x
            # elsewhere in this arc (Dashboard, mission_composer, journey_scheduler).
            # Delegate to the one function that already applies the fix rather than
            # re-deriving a second goal-path calculation here.
            from app.domains.mentor.services.lucy_service import resolve_current_lesson_id
            target = resolve_current_lesson_id(db, user)
        if target is None:
            return {}
        ex = db.query(Exercise).filter(Exercise.lesson_id == target).first()
        if not ex:
            return {}
        kind = getattr(ex.exercise_type, "value", ex.exercise_type)
        return {
            "id": str(ex.id),
            "kind": str(kind),
            "question": ex.question,
            "lesson_url": f"/learn/lessons/{target}",
        }

    # ---------------------------- 4. progress lookup ----------------------------
    def current_progress() -> dict:
        """Where the learner actually is: current lesson + completion counts.

        GOAL SCOPE (STEP 13, 2026-09-04): for a goal-first learner this must agree
        with the SAME goal-scoped lesson set current_journey.resolve() already
        computes for Dashboard/Journey/Mission (Pass 11) — a platform-wide
        "lessons_completed" count (the "0/154 instead of 2/8 requirements" class)
        or an off-goal `current_lesson` would contradict every other surface the
        learner is looking at. No new goal-path calculation: reuses
        current_journey.resolve() and lucy_service.resolve_current_lesson_id.
        """
        from app.domains.learning.services import current_journey as _cj
        from app.domains.mentor.services.lucy_service import resolve_current_lesson_id

        journey = _cj.resolve(db, user)
        current_lesson_id = resolve_current_lesson_id(db, user)
        current = None
        if current_lesson_id:
            lesson = db.query(ContentItem).filter(ContentItem.id == current_lesson_id).first()
            if lesson:
                current = _lesson_brief(lesson)

        if journey["kind"] == _cj.KIND_GOAL:
            goal_lesson_ids = {UUID(x) for x in (journey.get("lesson_ids") or []) if x}
            completed_q = db.query(LessonProgress).filter(
                LessonProgress.user_id == user_id,
                LessonProgress.completed.is_(True),
            )
            completed = (
                completed_q.filter(LessonProgress.lesson_id.in_(goal_lesson_ids)).count()
                if goal_lesson_ids else 0
            )
            track_label = journey.get("title")
        else:
            completed = (
                db.query(LessonProgress)
                .filter(LessonProgress.user_id == user_id, LessonProgress.completed.is_(True))
                .count()
            )
            track_label = getattr(user, "learning_track", None)

        return {
            "learning_track": track_label,
            "lessons_completed": completed,
            "current_lesson": current,
        }

    return [
        StructuredTool.from_function(
            func=search_curriculum,
            name="search_curriculum",
            description=(
                "Search the published curriculum for lessons matching a topic or title. "
                "Use when the learner asks about a topic and you want to point them at real material."
            ),
        ),
        StructuredTool.from_function(
            func=recent_mistakes,
            name="recent_mistakes",
            description=(
                "The learner's own recent incorrect exercise attempts. Use to connect a mistake "
                "they just made to ones they've made before."
            ),
        ),
        StructuredTool.from_function(
            func=find_practice_exercise,
            name="find_practice_exercise",
            description=(
                "Find an existing practice exercise to offer the learner. Optionally pass a "
                "lesson_id; otherwise their current lesson is used. Never invent an exercise — "
                "offer only what this returns."
            ),
        ),
        StructuredTool.from_function(
            func=current_progress,
            name="current_progress",
            description=(
                "Where the learner currently is: their track, how many lessons they've completed, "
                "and the lesson they're working on."
            ),
        ),
    ]
