# Praxis924 — admin-active-learners-drilldown schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Backs `GET /admin/analytics/active-learners` AND the `current_lesson` field on the per-learner
`LearnerReport` (learner-report-card-v2) — `CurrentLesson` is imported by both, never redefined,
so the list and the learner detail page can never describe "what they're working on" differently.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class CurrentLesson(BaseModel):
    lesson_id: str
    title: str
    technology: str
    # admin-learning-kpi-drilldowns: the domain/framework ("path") — resolved by
    # the SAME query as `technology` (both were already joined to reach it),
    # so every existing consumer gains this for free.
    domain: str
    framework: str


class ActiveLearnerRow(BaseModel):
    user_id: UUID
    full_name: str
    email: str
    avatar_url: Optional[str] = None
    completion_pct: int
    accuracy_pct: int
    # None (not a fabricated timestamp) if somehow no last-activity date resolved —
    # shouldn't happen for a learner who passed the active_learner_ids filter, but
    # the field stays honestly optional rather than asserting a guess.
    last_learning_activity: Optional[datetime] = None
    # Explicit absence (None), never a guessed lesson — see
    # analytics_metrics_service.current_lesson_for_users's docstring.
    current_lesson: Optional[CurrentLesson] = None


class ActiveLearnersResponse(BaseModel):
    items: List[ActiveLearnerRow]
    total: int
