# Praxis924 — admin-learning-kpi-drilldowns schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Backs `GET /admin/analytics/recent-completions` and `GET /admin/analytics/recent-attempts` —
platform-wide (across ALL learners), individual-event feeds, distinct from the per-learner
versions of these same lists (already built) and from grouped-count aggregates like `top_lessons`.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class RecentCompletionRow(BaseModel):
    user_id: UUID
    full_name: str
    email: str
    lesson_id: str
    lesson_title: str
    completed_at: datetime


class RecentCompletionsResponse(BaseModel):
    items: List[RecentCompletionRow]
    total: int


class RecentAttemptRow(BaseModel):
    attempt_id: str
    learner_id: UUID
    learner_name: str
    learner_email: str
    # None when the lesson row is gone; the attempt is still real history
    # (ADR 0010 — regeneration orphans attempts rather than deleting them).
    lesson_id: Optional[str] = None
    lesson_title: Optional[str] = None
    exercise_id: Optional[str] = None
    is_correct: bool
    answer: Optional[str] = None
    duration_ms: Optional[int] = None
    hint_count: Optional[int] = None
    created_at: datetime
    snapshot_available: bool
    question: str
    options: Optional[str] = None
    correct_answer: Optional[str] = None
    solution: Optional[str] = None
    objective: Optional[str] = None


class RecentAttemptsResponse(BaseModel):
    items: List[RecentAttemptRow]
    total: int
