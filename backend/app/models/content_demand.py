# Praxis924 — Content demand: the supply/demand bridge between learners and the curriculum.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""What learners' goals need that Praxis cannot teach yet.

This is NOT an admin notification. It is the signal that turns Praxis's content roadmap from a
guess into a measurement: a goal requires a canonical skill, no published lesson is tagged to
that skill, and that fact is recorded once per (learner, goal, skill). Admin then builds that
content ONCE, tags it, and every existing and future journey picks it up — no learner-specific
course is ever generated.

**Append-only demand, derived count.** A goal path is recomputed on every read, so a naive
"insert a row per gap" would inflate demand with page loads and make the queue meaningless. The
unique constraint below is the idempotency mechanism: the same learner asking for the same
skill under the same goal is ONE demand however many times their path is rebuilt. The admin
number is then derived (`count` over rows whose goal is still ACTIVE), never stored — an
archived or replaced goal stops counting the moment it is archived, without a cleanup job.

Rows are kept after the gap is filled: they are the history of what learners needed and when,
which is exactly what makes "was this content worth building?" answerable later.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class ContentDemandEvent(Base):
    __tablename__ = "content_demand_events"
    __table_args__ = (
        # ONE demand per learner + goal + skill. Recomputation must not inflate the queue.
        UniqueConstraint("user_id", "goal_id", "skill_id", name="uq_content_demand_learner_goal_skill"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    # CASCADE: demand belongs to the goal that asked for it. Deleting a goal deletes the ask;
    # archiving it (the normal path) keeps the row but stops it counting.
    goal_id = Column(
        UUID(as_uuid=True), ForeignKey("goal_targets.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    skill_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_nodes.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    occurred_at = Column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), server_default=func.now(),
    )
