# Praxis924 - Goal-to-Path P0 models.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
"""Goal Engine P0 persistence.

This is deliberately small: the durable learner-owned input is the target/JD and the
normalized requirement snapshot. The personalized path itself is recomputed from the
current skill graph, learner_skill_state, and content tags, so it does not become a
second progress or learner-state system.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.content import JSONColumn


class GoalTarget(Base):
    __tablename__ = "goal_targets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    title = Column(String(160), nullable=False)
    source_type = Column(String(20), nullable=False, default="jd", server_default="jd")
    source_text = Column(Text, nullable=False)
    extracted_requirements = Column(JSONColumn, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )
