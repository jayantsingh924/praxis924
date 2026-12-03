# Praxis924 — Diagnostic evidence acquisition (ADR 0032). Contract slice, not the full engine.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Find out what a learner already knows, instead of assuming they know nothing.

A brand-new learner has zero evidence, and `needs_assessment` says so honestly — but nothing
until now ACQUIRED the missing evidence. This module is that step, and it is deliberately
thin: no session object, no adaptive item selection, no readiness score. It exists to make the
contract in ADR 0032 executable and testable.

The rules it enforces (all from the ADR, all load-bearing):

* **Only UNKNOWN skills are diagnosable** (D1). A skill with real evidence is never diagnosed,
  which is what makes "does a wrong diagnostic answer destroy mastery?" unanswerable by
  construction — there is nothing to destroy. If that rule is ever relaxed, reopen the ADR
  first: "I never studied this" and "I studied this and got it wrong" would become one signal.
* **Marked, not hidden** (D2): a diagnostic answer is a real attempt with `source="diagnostic"`,
  flowing through the SAME mastery single writer. No parallel learner model.
* **No fabricated learning** (D3): no lesson completion, no time-spent, no streak or XP. The
  learner did not study; they were asked.
* **Selection reuses the content graph** (D4): existing skill-tagged exercises only.
* **The stopping rule is the Assertion Policy, not a question count** (D5).
"""
import logging
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import ContentItem, ContentStatus, Exercise
from app.domains.learning.models.progress import ExerciseAttempt
from app.domains.learning.repositories.mastery_repository import mastery_repository
from app.domains.learning.services import assertion_service as asrt

logger = logging.getLogger("Praxis924.Diagnostic")

SOURCE = "diagnostic"
# A budget, not a target: diagnosis stops the moment the Assertion Policy can speak (D5).
# Sized to the policy's own thresholds (MIN_ATTEMPTS_ANY=3, MIN_DISTINCT_ANY=2) plus headroom
# for wrong answers, so a learner is never asked more than a handful per skill.
MAX_ITEMS_PER_SKILL = 5

# Why a skill cannot be diagnosed. Returned instead of an empty list so a caller can tell
# "already known" from "we have nothing to ask" — they need opposite handling.
ALREADY_EVIDENCED = "already_evidenced"
NO_ITEMS = "no_items"


def is_diagnosable(db: Session, user_id: UUID, skill_id: UUID, now) -> tuple[bool, str | None]:
    """D1: only skills the Assertion Policy calls UNKNOWN."""
    view = mastery_repository.get_state_view(db, user_id, skill_id, now)
    if view.exists and view.attempts > 0 and view.state != asrt.UNKNOWN:
        return False, ALREADY_EVIDENCED
    return True, None


def select_items(db: Session, *, user_id: UUID, skill_id: UUID, now, limit: int | None = None) -> dict:
    """Representative items for one skill, from PUBLISHED lessons only (D4).

    Returns `{"items": [Exercise], "reason": str|None}`. A skill with no tagged exercises is
    not diagnosable — it stays `needs_assessment` rather than being silently promoted, and the
    missing items are the same content-supply signal the demand queue already surfaces.
    """
    ok, reason = is_diagnosable(db, user_id, skill_id, now)
    if not ok:
        return {"items": [], "reason": reason}

    budget = limit or MAX_ITEMS_PER_SKILL
    # Skip items this learner has already answered: re-asking them measures memory of the
    # question, not the skill.
    answered = {
        r[0] for r in db.query(ExerciseAttempt.exercise_id)
        .filter(ExerciseAttempt.user_id == user_id, ExerciseAttempt.exercise_id.isnot(None)).all()
    }
    items = (
        db.query(Exercise)
        .join(ContentItem, ContentItem.id == Exercise.lesson_id)
        .filter(
            Exercise.skill_id == skill_id,
            ContentItem.status == ContentStatus.published,
            ContentItem.deleted_at.is_(None),
        )
        .order_by(Exercise.order_index, Exercise.id)
        .all()
    )
    items = [e for e in items if e.id not in answered]
    if not items:
        return {"items": [], "reason": NO_ITEMS}
    return {"items": items[:budget], "reason": None}


def record_answer(db: Session, *, user_id: UUID, exercise: Exercise, is_correct: bool,
                  answer: str | None, now) -> dict:
    """Record ONE diagnostic answer and report whether the skill is now assessed.

    Goes through `progress_repository.record_attempt` — the same path practice uses, marked
    `source="diagnostic"` — so the attempt stream stays single, immutable and replayable, and
    mastery is still written by ADR 0019's single writer.

    **`lesson_id` is deliberately NOT passed** (D3). That parameter is what drives lesson
    completion and the legacy `completed` bridge; passing the exercise's lesson here would
    credit the learner with finishing a lesson they never opened, and quietly inflate every
    progress surface with study that did not happen.
    """
    from app.domains.learning.repositories.progress_repository import progress_repository

    progress_repository.record_attempt(
        db, user_id=user_id, exercise_id=exercise.id, lesson_id=None,
        is_correct=is_correct, answer=answer, source=SOURCE,
    )
    return assessment_state(db, user_id=user_id, skill_id=exercise.skill_id, now=now)


def assessment_state(db: Session, *, user_id: UUID, skill_id: UUID, now) -> dict:
    """D5: the stopping rule IS the Assertion Policy. `assessed` becomes true when the skill
    leaves UNKNOWN — the same threshold the rest of Mentor OS uses to decide it may speak.
    Inventing a second definition of "enough evidence" here is how two of them start to
    disagree."""
    view = mastery_repository.get_state_view(db, user_id, skill_id, now)
    return {
        "skill_id": str(skill_id),
        "state": view.state,
        "assessed": view.state != asrt.UNKNOWN,
        "attempts": view.attempts,
        "distinct_items": view.distinct_items,
        "certainty": round(view.certainty, 3),
        "effective_mastery": round(view.effective_mastery, 3),
    }
