# Praxis924 — Diagnostic session (ADR 0032). The smallest thing that acquires evidence.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Find out what a new learner already knows, before planning anything for them.

**The session is DERIVED, not stored.** It is exactly "the required skills of my active goal
that the Assertion Policy still calls UNKNOWN, and which have items to ask" — all of which is
already answerable from the goal, the learner state and the content graph. A session table
would be a fourth place claiming to know where the learner is, and this codebase has spent
several slices removing exactly that (see the Journey Authority work). Abandoning a diagnostic
therefore costs nothing and resuming needs no recovery logic: the plan simply recomputes.

Grading happens SERVER-SIDE against the exercise's stored answer. Practice lets the client
report `is_correct` because the learner is studying and the stakes are their own; an assessment
that accepts a self-reported score is not an assessment.
"""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ResourceNotFoundError, ValidationError
from app.domains.curriculum.models.content import Exercise
from app.domains.identity.models.user import User
from app.domains.learning.services import diagnostic_service as dx
from app.engine import get_engine

router = APIRouter()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _item_out(exercise: Exercise) -> dict:
    """The learner never receives the answer key — the whole point is to find out what they
    know, and shipping `answer` to the client would make the result meaningless."""
    import json

    options = []
    if exercise.options:
        try:
            options = json.loads(exercise.options)
        except (ValueError, TypeError):
            options = []
    return {
        "exercise_id": str(exercise.id),
        "question": exercise.question,
        "options": options,
        "skill_id": str(exercise.skill_id) if exercise.skill_id else None,
    }


# fix-first-learner-onboarding D11. `complete` alone could not tell "Praxis checked what it
# could" from "Praxis had nothing to ask": the audit (F4) found a learner with ZERO assessable
# items shown "All set". The status says which one it is; `complete` is kept for old clients
# and is true only for a real finish.
IN_PROGRESS = "in_progress"
COMPLETE = "complete"
NOTHING_TO_ASSESS = "nothing_to_assess"


def _plan(db: Session, user: User) -> dict:
    """Which of the goal's required skills still need assessing, and the next item to ask.

    `assessed_count` counts EVERY required skill the Assertion Policy can speak about. It used
    to count only the listed skills, and an assessed skill leaves the list (its gap stops being
    `needs_assessment`), so the count was always 0 and could not support a real "complete".
    """
    goal = get_engine().path_planner.active_for_user(db, user.id)
    if goal is None:
        return {"has_goal": False, "skills": [], "next_item": None,
                "status": NOTHING_TO_ASSESS, "complete": False}

    now = _now()
    path = get_engine().path_planner.build_path(db, goal=goal, now=now)
    skills = []
    next_item = None
    assessed_count = 0
    for gap in path["gaps"]:
        # `gap["skill_id"]` is serialised as a string for the wire; the repositories query a
        # UUID column, and a str silently matches nothing (SQLite raises outright).
        skill_id = UUID(str(gap["skill_id"]))
        state = dx.assessment_state(db, user_id=user.id, skill_id=skill_id, now=now)
        if state["assessed"]:
            assessed_count += 1
            continue
        # Only skills with NO evidence are offered. A skill whose old evidence has decayed back
        # to UNKNOWN is `needs_validation` and is re-checked by practice, not by this panel.
        if gap["status"] != "needs_assessment":
            continue
        picked = dx.select_items(db, user_id=user.id, skill_id=skill_id, now=now)
        skills.append({
            "skill_id": str(skill_id),
            "skill_name": gap["skill_name"],
            "assessed": False,
            "items_available": len(picked["items"]),
            # "no_items" is not a failure — it is the honest answer that Praxis cannot ask
            # about this skill yet, and the same content-supply signal the demand queue shows.
            "reason": picked["reason"],
        })
        if next_item is None and picked["items"]:
            next_item = _item_out(picked["items"][0])

    if next_item is not None:
        status = IN_PROGRESS
    elif assessed_count > 0:
        status = COMPLETE
    else:
        status = NOTHING_TO_ASSESS
    return {
        "has_goal": True,
        "goal_title": path["title"],
        "skills": skills,
        "next_item": next_item,
        "status": status,
        "complete": status == COMPLETE,
        "assessed_count": assessed_count,
        "remaining_count": sum(1 for s in skills if s["items_available"]),
        # Skills Praxis cannot check yet, named so the panel can say so instead of "All set".
        "unassessable": [s["skill_name"] for s in skills if not s["items_available"]],
    }


@router.get("/plan")
def get_diagnostic_plan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """What is left to assess for the learner's active goal. Recomputed every call."""
    return _plan(db, user)


@router.post("/answer")
def submit_diagnostic_answer(
    payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Answer ONE diagnostic item. Graded server-side; recorded as diagnostic evidence.

    Refuses an item whose skill is no longer diagnosable (ADR 0032 D1) rather than recording
    it quietly — that guard is what keeps a diagnostic answer from ever touching evidence the
    learner has already earned.
    """
    raw_id = payload.get("exercise_id")
    if not raw_id:
        raise ValidationError("exercise_id is required")
    try:
        exercise_id = UUID(str(raw_id))     # the wire carries a string; the column is a UUID
    except (ValueError, TypeError):
        raise ValidationError("exercise_id must be a UUID")
    exercise = db.query(Exercise).filter(Exercise.id == exercise_id).first()
    if exercise is None:
        raise ResourceNotFoundError("Exercise not found")
    if not exercise.skill_id:
        raise ValidationError("This exercise is not tagged to a skill and cannot assess anything")

    now = _now()
    ok, reason = dx.is_diagnosable(db, user.id, exercise.skill_id, now)
    if not ok:
        raise ValidationError(f"This skill is not being assessed ({reason})")

    given = payload.get("answer")
    correct_answer = (exercise.answer or "").strip()
    is_correct = bool(correct_answer) and str(given or "").strip().lower() == correct_answer.lower()

    state = dx.record_answer(
        db, user_id=user.id, exercise=exercise, is_correct=is_correct, answer=given, now=now)
    return {"is_correct": is_correct, "skill": state, "plan": _plan(db, user)}
