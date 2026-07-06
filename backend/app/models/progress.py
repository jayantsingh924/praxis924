# Praxis924 — learner progress tracking (lesson completion + exercise attempts).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

import uuid
from datetime import datetime

from sqlalchemy import Column, Boolean, DateTime, Date, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base

# Spaced-repetition intervals (days between reviews): day-1, day-3, week, 2-weeks, month.
SPACED_INTERVALS = [1, 3, 7, 14, 30]


class LessonProgress(Base):
    """One row per (learner, lesson) once the learner marks it complete."""
    __tablename__ = "lesson_progress"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    completed = Column(Boolean, nullable=False, default=True)
    challenge_passed = Column(Boolean, nullable=False, default=False)
    # No default: set explicitly on completion only. A default would stamp rows
    # created via challenge-passed (completed=False) with a phantom completion time.
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_progress_user_lesson"),
    )


class ExerciseAttempt(Base):
    """A single graded exercise attempt by a learner (one row per submission)."""
    __tablename__ = "exercise_attempts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exercise_id = Column(UUID(as_uuid=True), ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=True, index=True)
    is_correct = Column(Boolean, nullable=False, default=False)
    answer = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class ReviewSchedule(Base):
    """Spaced-repetition schedule: one row per (learner, lesson) once completed.

    interval_index is a pointer into SPACED_INTERVALS.  On each successful review
    it advances (harder → easier retention curve); on forgetting it resets to 0.
    """
    __tablename__ = "review_schedules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    interval_index = Column(Integer, nullable=False, default=0)
    next_review_date = Column(Date, nullable=False, index=True)
    last_reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_review_schedule_user_lesson"),
    )
