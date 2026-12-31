# Praxis924 — learner progress tracking (lesson completion + exercise attempts).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Boolean, DateTime, Date, ForeignKey, Integer, Text, UniqueConstraint, func, String
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base

# Spaced-repetition intervals (days between reviews): day-1, day-3, week, 2-weeks, month.
SPACED_INTERVALS = [1, 3, 7, 14, 30]


class LessonProgress(Base):
    """One row per (learner, lesson). Historically created on completion only;
    since the Completion State Machine (contract 2026-07-31) the row is also
    created by the OPEN act (first visit → `reading` state), so `completed=False`
    rows are normal. The row stores explicit learner ACTS; the canonical
    `lesson_state` is always DERIVED from these facts (lesson_state_service),
    never stored (contract D2)."""
    __tablename__ = "lesson_progress"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    completed = Column(Boolean, nullable=False, default=True)
    challenge_passed = Column(Boolean, nullable=False, default=False)
    # No default: set explicitly on completion only. A default would stamp rows
    # created via challenge-passed (completed=False) with a phantom completion time.
    completed_at = Column(DateTime(timezone=True), nullable=True)
    # Completion State Machine explicit acts (contract D4 + Amendment 1 / OQ-1).
    # Both are learner-initiated moments, never inferred (C5: no scroll/time
    # telemetry): "I finished reading" and "I reviewed my wrong answers".
    # Nullable = act not taken; migration fa7bd293c9c0 → <next> adds them, and
    # create_all cannot (ALTER on an existing table — hybrid-migration rule).
    reading_finished_at = Column(DateTime(timezone=True), nullable=True)
    quiz_reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_progress_user_lesson"),
    )


class ExerciseAttempt(Base):
    """A single graded exercise attempt by a learner (one row per submission).

    `exercise_id` is nullable and SET NULL on purpose: regeneration replaces a
    lesson's Exercise rows, and a CASCADE here silently deleted every learner's
    attempt history for that lesson.  An attempt is a historical record of what
    the learner did — it must outlive the content it was answered against.  Code
    reading an attempt MUST therefore treat its exercise as possibly gone.
    """
    __tablename__ = "exercise_attempts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    exercise_id = Column(UUID(as_uuid=True), ForeignKey("exercises.id", ondelete="SET NULL"), nullable=True, index=True)
    # The immutable snapshot of the content this attempt was answered against
    # (Stage 3). `exercise_id` says WHICH exercise; this says WHAT IT SAID at the
    # time — regeneration rewrites the exercise but never this row's referent.
    #
    # Nullable with no cascade, and NULL is a real, expected state: attempts
    # recorded before Stage 3 have no snapshot and are rendered as "question no
    # longer available" rather than being shown today's content, which the
    # learner never saw. Never backfill this column.
    exercise_revision_id = Column(
        UUID(as_uuid=True), ForeignKey("exercise_revisions.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=True, index=True)
    is_correct = Column(Boolean, nullable=False, default=False)
    answer = Column(Text, nullable=True)
    # WHICH KIND of event this is (ADR 0032). "practice" = the learner studied and then
    # answered; "diagnostic" = Praxis asked in order to find out what they already know.
    # Both feed the same single writer and the same learner model — the marker exists so the
    # two remain distinguishable in the stream, because "I never studied this" and "I studied
    # this and got it wrong" are different facts about a learner.
    # "recall" = the quick recall at the end of the reading: formative, see `evidence`.
    # Defaults to practice, so every pre-existing row keeps exactly its current meaning.
    source = Column(String(16), nullable=False, default="practice", server_default="practice")
    # Mentor OS Phase 1 (ADR 0019 §9): instrumentation for the memorize-vs-understood
    # detector. Nullable + unused until the Phase-3 client wiring — present now so that
    # sharper detector needs no later schema change. Never inferred; NULL is expected.
    hint_count = Column(Integer, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), index=True)

    @classmethod
    def studied(cls):
        """Attempts that count as study. A skill-check answer is evidence of what someone
        already knew, so it earns no XP, streak or activity (ADR 0032, D3)."""
        return cls.source != "diagnostic"

    @classmethod
    def evidence(cls):
        """Attempts that say what the learner knows. A quick recall answer does not: it is given
        with the lesson still on the page, and the same question comes again in the quiz."""
        return cls.source != "recall"

    @classmethod
    def quizzed(cls):
        """Attempts that belong to the lesson's quiz: its score, its answers, its completion."""
        return cls.source.notin_(("diagnostic", "recall"))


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
    last_reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_review_schedule_user_lesson"),
    )
