# Praxis924 — schemas for learner search + follow + peer progress viewing.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class PublicUserOut(BaseModel):
    """A user's public-facing profile card — no email, phone, or other private fields."""
    id: UUID
    full_name: str
    avatar_url: Optional[str] = None
    target_role: Optional[str] = None
    is_following: bool = False      # caller → this user
    follows_me: bool = False        # this user → caller (both true == can message)

    model_config = {"from_attributes": True}


class FollowCounts(BaseModel):
    followers: int
    following: int


class PeopleListResponse(BaseModel):
    items: List[PublicUserOut]
    total: int


class ProgressSummaryOut(BaseModel):
    lessons_completed: int
    lessons_total: int
    completion_pct: int
    exercises_attempted: int
    exercises_correct: int
    accuracy_pct: int
    active_days: int
    streak_days: int


class FrameworkProgressOut(BaseModel):
    framework_id: UUID
    framework_name: str
    technology_name: str
    lessons_completed: int
    lessons_total: int
    completion_pct: int


class UserProgressOut(BaseModel):
    user: PublicUserOut
    overall: ProgressSummaryOut
    courses: List[FrameworkProgressOut]


class FeedItemOut(BaseModel):
    """One entry in the followed-users activity feed. `kind` distinguishes
    `lesson_completed` from `challenge_passed` — both share the same shape."""
    kind: str
    user: PublicUserOut
    lesson_id: UUID
    lesson_title: str
    at: datetime
