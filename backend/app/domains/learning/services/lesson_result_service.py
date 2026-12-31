# Praxis924 — one lesson's result: adds up what the learner did there, and decides nothing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Computed from the attempts on every read and never stored, so it cannot drift from them.

It does not say what to do next (journey_authority) or what has been mastered (Mentor OS).

* The score is the FIRST answer to each question. Retries only move `latest_correct`.
* Unanswered questions stay in the total, and there is no score until none are left.
* Skill-check answers are not quiz answers (ADR 0032, D3).
"""
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.domains.curriculum.models.content import Exercise
from app.domains.curriculum.services import lesson_state_service as ladder

NO_QUIZ, NOT_STARTED, IN_PROGRESS, COMPLETE, NOT_RECORDED = (
    "no_quiz", "not_started", "in_progress", "complete", "not_recorded",
)


def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def quiz_result(db: Session, user_id: UUID, lesson_id: UUID) -> dict:
    exercises = db.query(Exercise).filter(
        Exercise.lesson_id == lesson_id, Exercise.exercise_type.in_(ladder.GRADEABLE_TYPES)).all()
    latest, first = ladder.attempts_per_exercise(db, user_id, [e.id for e in exercises])
    finished = ladder.LADDER.index(ladder.derive(db, user_id, lesson_id).state) >= ladder.LADDER.index(ladder.QUIZ_DONE)
    missing = [e for e in exercises if e.id not in first]

    total, new_questions = len(exercises), 0
    if first and finished and missing:
        # A question written after the learner's last first answer was never theirs to answer.
        done_at = max(_aware(a.created_at) for a in first.values())
        if all(_aware(e.created_at) > done_at for e in missing):
            total, new_questions, missing = len(first), len(missing), []

    if not exercises:
        status = NO_QUIZ
    elif not missing:
        status = COMPLETE
    elif first:
        status = IN_PROGRESS
    else:
        # Finished before answers were kept: say so, never show it as zero.
        status = NOT_RECORDED if finished else NOT_STARTED

    first_correct = sum(a.is_correct for a in first.values())
    return {
        "status": status, "total": total, "answered": len(first),
        "first_correct": first_correct, "latest_correct": sum(a.is_correct for a in latest.values()),
        "score": round(100 * first_correct / total) if status == COMPLETE else None,
        "new_questions": new_questions,
    }
