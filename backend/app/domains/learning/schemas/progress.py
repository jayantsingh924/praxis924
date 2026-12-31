# Praxis924 — learner progress schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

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
    """One quiz answer. The server marks it: an `is_correct` from an older client is ignored."""
    answer: Optional[str] = None
    # Position in the question's stored options, which survives translation; the text does not.
    option_index: Optional[int] = None
    content_version: Optional[str] = None
    lesson_id: Optional[UUID] = None
    # Answered in the lesson's quick recall, not in its quiz.
    recall: bool = False


class QuizResultOut(BaseModel):
    """See lesson_result_service. `score` is null until every question has a first answer."""
    status: str
    total: int
    answered: int
    first_correct: int
    latest_correct: int
    score: Optional[int] = None
    new_questions: int = 0


class LessonResultOut(BaseModel):
    lesson_id: UUID
    quiz: QuizResultOut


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
    # Audit G1 (additive, 2026-08-04): the lesson's home technology, so a consumer can
    # split "due in your track" from "due elsewhere" and LABEL the latter — the queue
    # itself stays deliberately cross-track (reviews are earned retention schedules,
    # never discarded on a track switch).
    technology_slug: str = ""
    technology_name: str = ""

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
    # The same, for the quick recall. Kept apart so an answer there never shows up in the quiz.
    recall: list[ExerciseAttemptOut] = []


class NextActionOut(BaseModel):
    """Journey Authority (contract 2026-08-02) — the ONE thing to do next, and where.

    `reason_code` is a CODE, never a sentence (A1): the Authority says what and why-as-a-
    code, the Observation Engine renders the human line. Two why-generators would
    contradict each other, which is the audit this came from, in miniature.

    `certainty` is RULE certainty, deliberately NOT named `confidence` (A2): the sibling
    field `confidence` on LessonStateOut already means mastery-evidence strength, and two
    fields named `confidence` on payloads one screen consumes is exactly how this project
    ended up with five words for one state."""
    act: str
    lesson_id: Optional[UUID] = None
    reason_code: str
    certainty: str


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
    # Journey Authority, D7: carried on the payload every surface ALREADY fetches, so
    # the scoped answer costs zero new round trips. Optional so the bulk read can skip
    # it without inventing a null-shaped act.
    next_action: Optional[NextActionOut] = None


class ReviewRequest(BaseModel):
    remembered: bool = True


class ReviewResultOut(BaseModel):
    lesson_id: UUID
    interval_index: int
    next_review_date: date
    last_reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
