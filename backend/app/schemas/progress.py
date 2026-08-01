# Praxis924 — learner progress schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from uuid import UUID
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field


class LessonProgressOut(BaseModel):
    lesson_id: UUID
    completed: bool
    challenge_passed: bool
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CompleteRequest(BaseModel):
    completed: bool = True


class AttemptRequest(BaseModel):
    is_correct: bool
    answer: Optional[str] = None
    lesson_id: Optional[UUID] = None


class ProgressSummaryOut(BaseModel):
    lessons_completed: int
    lessons_total: int
    completion_pct: int
    exercises_attempted: int
    exercises_correct: int
    accuracy_pct: int
    active_days: int
    streak_days: int


class ReviewItemOut(BaseModel):
    lesson_id: UUID
    lesson_title: str
    lesson_slug: str
    next_review_date: date
    interval_index: int
    last_reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ExerciseAttemptOut(BaseModel):
    """The learner's own latest attempt at one exercise (Step 2, contract D5).

    `stale` is the honesty flag: the exercise was regenerated since this attempt,
    so the answer belongs to a question the learner can no longer see. Callers
    must NOT restore a stale answer onto today's question (same reasoning as
    exercise_revisions.resolve_attempt_content)."""
    exercise_id: UUID
    attempt_id: UUID
    is_correct: bool
    answer: Optional[str] = None
    created_at: datetime
    attempts: int
    stale: bool = False


class LessonAttemptsOut(BaseModel):
    lesson_id: UUID
    attempts: list[ExerciseAttemptOut]


class LessonStateOut(BaseModel):
    """The canonical Completion State Machine payload (contract 2026-07-31).
    `state` is the owner's ladder; `confidence` is engine confidence, present only
    at mastered ('provisional' | 'high'); `challenge_proven` is the separate
    strongest-evidence marker (OQ-3: never a mastery gate)."""
    lesson_id: UUID
    state: str
    confidence: str = ""
    challenge_proven: bool = False
    # default_factory, not `= {}`: Pydantic v2 does copy mutable defaults, but a
    # bare mutable literal is the kind of thing that only stays safe by accident.
    facts: dict = Field(default_factory=dict)


class ReviewRequest(BaseModel):
    remembered: bool = True


class ReviewResultOut(BaseModel):
    lesson_id: UUID
    interval_index: int
    next_review_date: date
    last_reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
