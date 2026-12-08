# Praxis924 - Goal-to-Path P0 models.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""Goal Engine P0 persistence.

This is deliberately small: the durable learner-owned input is the target/JD and the
normalized requirement snapshot. The personalized path itself is recomputed from the
current skill graph, learner_skill_state, and content tags, so it does not become a
second progress or learner-state system.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.domains.curriculum.models.content import JSONColumn


class GoalTarget(Base):
    __tablename__ = "goal_targets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    title = Column(String(160), nullable=False)
    # WHY the learner is here, carried from onboarding's step 1 (`User.goal` already stores
    # this vocabulary: interview_prep | skill_enhancement | job_switch | certification).
    # Nullable because a goal can also be created straight from a pasted JD, before any
    # onboarding answer exists.
    goal_type = Column(String(40), nullable=True)
    # WHAT the target is expressed as. Deliberately a plain string, not an enum: role /
    # certification / skill / course join `jd` without a migration, and nothing downstream of
    # extraction cares where the requirements came from.
    source_type = Column(String(20), nullable=False, default="jd", server_default="jd")
    # ONE learner -> ONE active goal -> ONE active journey (product rule, 2026-08-20).
    # This was previously true only by accident — `latest_for_user()` returned whichever goal
    # was saved last — which would have quietly become "one active journey" meaning "the most
    # recent row" the moment a second goal existed. `active | archived`; changing goals
    # archives the old one rather than deleting it, so the target a learner worked toward
    # survives as history.
    status = Column(String(16), nullable=False, default="active", server_default="active", index=True)
    # Optional learner-selected target date. Existing goals stay untimed; newly created
    # JD goals can opt into a 12/16/24-week plan without changing the evidence model.
    target_date = Column(Date, nullable=True)
    source_text = Column(Text, nullable=False)
    extracted_requirements = Column(JSONColumn, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )
