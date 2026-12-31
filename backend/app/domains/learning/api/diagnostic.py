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
from app.domains.learning.services.goal_path_service import goal_path_service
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
    """Which of the goal's required skills still need checking, the next item to ask, and how
    far along the learner is.

    `assessed_count` counts every required skill that needs no question (checked here, or known
    from practice). `progress` counts only the check itself, so the panel can say "skill 2 of 5".
    """
    goal = get_engine().path_planner.active_for_user(db, user.id)
    if goal is None:
        return {"has_goal": False, "skills": [], "next_item": None,
                "status": NOTHING_TO_ASSESS, "complete": False}

    now = _now()
    path = get_engine().path_planner.build_path(db, goal=goal, now=now)
    # `gap["skill_id"]` is serialised as a string for the wire; the repositories query a UUID
    # column, and a str silently matches nothing (SQLite raises outright).
    answers = dx.check_answers(db, user.id, [UUID(str(g["skill_id"])) for g in path["gaps"]])
    skills = []
    next_item = current = None
    assessed_count = checked = left_min = left_max = 0
    for gap in path["gaps"]:
        skill_id = UUID(str(gap["skill_id"]))
        given = answers[skill_id]
        # Practice evidence closes the check for a skill, even an old one that has faded: that
        # is `needs_validation`, re-checked by practice and not by this panel.
        practised = gap["attempts"] > len(given)
        picked = {"items": [], "reason": None}
        if not practised and not dx.settled(given):
            picked = dx.select_items(db, user_id=user.id, skill_id=skill_id, now=now)
        if practised or given and not picked["items"]:
            assessed_count += 1
            checked += bool(given)
            continue
        skills.append({
            "skill_id": str(skill_id),
            "skill_name": gap["skill_name"],
            "assessed": False,
            "items_available": len(picked["items"]),
            # "no_items" is not a failure — it is the honest answer that Praxis cannot ask
            # about this skill yet, and the same content-supply signal the demand queue shows.
            "reason": picked["reason"],
        })
        if not picked["items"]:
            continue
        low, high = dx.questions_left(given)
        high = min(high, len(picked["items"]))
        left_min += min(low, high)
        left_max += high
        if next_item is None:
            next_item = _item_out(picked["items"][0])
            current = {"skill_name": gap["skill_name"], "question_number": len(given) + 1,
                       "questions_max": len(given) + high}

    if next_item is not None:
        status = IN_PROGRESS
    elif assessed_count > 0:
        status = COMPLETE
    else:
        status = NOTHING_TO_ASSESS
    remaining = sum(1 for s in skills if s["items_available"])
    every_answer = [a for given in answers.values() for a in given]
    return {
        "has_goal": True,
        "goal_title": path["title"],
        "skills": skills,
        "next_item": next_item,
        "current": current,
        "progress": {
            "skills_done": checked, "skills_total": checked + remaining,
            "answered": len(every_answer), "correct": sum(1 for a in every_answer if a.correct),
            "left_min": left_min, "left_max": left_max,
        },
        "status": status,
        "complete": status == COMPLETE,
        "assessed_count": assessed_count,
        "remaining_count": remaining,
        # Skills Praxis cannot check yet, named so the panel can say so instead of "All set".
        "unassessable": [s["skill_name"] for s in skills if not s["items_available"]],
    }


@router.get("/plan")
def get_diagnostic_plan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """What is left to assess for the learner's active goal. Recomputed every call."""
    return _plan(db, user)


@router.get("/results")
def get_diagnostic_results(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """What the skill check found and what it did to the plan, per skill.

    The verdict is the goal path's own current status, so this page can never disagree with the
    plan. Correct answers are included: the learner has already answered these questions, and an
    answered question is never asked again.
    """
    return _results(db, user)


def _results(db: Session, user: User) -> dict:
    goal = get_engine().path_planner.active_for_user(db, user.id)
    if goal is None:
        return {"skills": [], "answered": 0, "correct": 0, "removed_lessons": 0}
    path = get_engine().path_planner.build_path(db, goal=goal, now=_now())
    answers = dx.check_answers(db, user.id, [UUID(str(g["skill_id"])) for g in path["gaps"]])
    removed = {i["skill_id"]: i["removed_lessons"] for i in path["skipped"]}
    kept: dict[str, list[dict]] = {}
    for item in path["path"]:
        if item["action"] == "learn":
            kept.setdefault(item["skill_id"], []).append(
                {"id": item["lesson_id"], "title": item["lesson_title"]})
    skills = []
    for gap in path["gaps"]:
        given = answers[UUID(str(gap["skill_id"]))]
        if not given:
            continue
        skills.append({
            "skill_id": gap["skill_id"],
            "skill_name": gap["skill_name"],
            "status": gap["status"],
            # The check may still be running: "almost there" would then be premature.
            "settled": dx.is_diagnosable(db, user.id, UUID(str(gap["skill_id"])), _now())[0] is False,
            # Practice since the check can change the verdict; say so instead of implying the
            # answers below explain it alone.
            "practised_since": gap["attempts"] > len(given),
            "correct": sum(1 for a in given if a.correct),
            "asked": len(given),
            "removed_lessons": removed.get(gap["skill_id"], []),
            "kept_lessons": kept.get(gap["skill_id"], []),
            "questions": [_answer_out(a) for a in given],
        })
    return {
        "skills": skills,
        "answered": sum(s["asked"] for s in skills),
        "correct": sum(s["correct"] for s in skills),
        "removed_lessons": sum(len(s["removed_lessons"]) for s in skills),
    }


def _answer_out(given: dx.CheckAnswer) -> dict:
    return {
        "question": given.asked.question,
        "your_answer": given.answer,
        "correct_answer": given.asked.answer,
        "is_correct": given.correct,
    }


@router.post("/answer")
def submit_diagnostic_answer(
    payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    """Answer ONE diagnostic item. Graded server-side; recorded as diagnostic evidence.

    An empty `answer` means "I don't know". It counts as not knowing the skill, which is what
    the learner said, and ends that skill's questions.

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

    answered = dx.check_answers(db, user.id, [exercise.skill_id])[exercise.skill_id]
    if any(a.exercise.id == exercise.id for a in answered):
        # A double click must not count one question twice.
        raise ValidationError("This question is already answered")

    given = str(payload.get("answer") or "").strip() or None
    correct_answer = (exercise.answer or "").strip()
    is_correct = bool(correct_answer and given) and given.lower() == correct_answer.lower()

    state = dx.record_answer(
        db, user_id=user.id, exercise=exercise, is_correct=is_correct, answer=given, now=now)
    # Today's recommendations were built before this answer; the next read rebuilds them.
    goal_path_service._invalidate_daily_plan(db, user.id)
    skill_id = str(exercise.skill_id)
    return {
        "is_correct": is_correct, "skill": state, "plan": _plan(db, user),
        # This skill's row of `/results`, once it needs no more questions: the verdict and what
        # it did to the plan, told at the moment it happens.
        "skill_result": next(
            (s for s in _results(db, user)["skills"] if s["skill_id"] == skill_id and s["settled"]), None),
        # Safe to show now: an answered question is never asked again.
        "correct_answer": exercise.answer, "solution": exercise.solution,
    }
