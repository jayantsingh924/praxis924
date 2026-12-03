# Praxis924 — persisted coding challenges + learner attempts.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer, ForeignKey, JSON, func
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.core.database import Base

# JSONB on Postgres (prod), plain JSON elsewhere (unit tests run on SQLite).
JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class LessonChallenge(Base):
    """One proposed coding challenge for a lesson.

    The question list (title/difficulty/topics/blurb) is generated once per lesson and
    persisted; the full problem (description/examples/starting code) is generated lazily
    the first time any learner opens the question, then served from the DB for everyone.
    This keeps LLM cost at ~1x per lesson instead of ~1x per learner per visit, and keeps
    the questions consistent across sessions.
    """
    __tablename__ = "lesson_challenges"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    order_index = Column(Integer, nullable=False, default=0)
    # Mentor OS: the canonical skill this challenge is evidence for — derived from the
    # lesson's modal assessed skill (exercises.skill_id) at creation, mirroring
    # Exercise.skill_id. SET NULL so re-deriving the skill graph never destroys the
    # challenge. Queries MUST tolerate skill_id IS NULL (ADR 0019 INV-F / D22 — an
    # untagged challenge grades normally but emits no learner-model evidence).
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )

    # Summary (list view) — always present.
    title = Column(String(300), nullable=False)
    difficulty = Column(String(20), nullable=False, default="Easy")   # Easy | Medium | Hard
    topics = Column(JSONColumn, nullable=False, default=list)
    blurb = Column(Text, nullable=False, default="")

    # Full problem — filled on first open (is_generated flips to True).
    is_generated = Column(Boolean, nullable=False, default=False)
    description = Column(Text, nullable=False, default="")
    starting_code = Column(Text, nullable=False, default="")
    examples = Column(JSONColumn, nullable=False, default=list)        # [{input, output, explanation}]
    constraints = Column(JSONColumn, nullable=False, default=list)     # ["1 <= n <= 1000", ...]
    hints = Column(JSONColumn, nullable=False, default=list)
    follow_up = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))


class ChallengeAttempt(Base):
    """One graded submission (Run or Submit) by a learner against a challenge.

    Stores the code, verdict, and structured AI scores — powers per-question solved
    state, submission history, and topic-level analytics.
    """
    __tablename__ = "challenge_attempts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    challenge_id = Column(
        UUID(as_uuid=True), ForeignKey("lesson_challenges.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    lesson_id = Column(
        UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    code = Column(Text, nullable=False)
    is_submit = Column(Boolean, nullable=False, default=True)   # False = "Run" (practice check)
    passed = Column(Boolean, nullable=False, default=False)
    feedback = Column(Text, nullable=False, default="")
    scores = Column(JSONColumn, nullable=True)                  # {"correctness": 0-100, "complexity": .., "style": ..}
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), index=True)
