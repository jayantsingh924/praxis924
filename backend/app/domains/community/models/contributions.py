# Praxis924 — lesson contribution (community-submitted lessons awaiting admin review).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
import enum
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Text, String, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class ContributionStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class LessonContribution(Base):
    """A lesson submitted by any authenticated learner for admin review.

    On approval the admin imports it as a draft ContentItem in the chosen
    framework. On rejection the submitter gets feedback."""
    __tablename__ = "lesson_contributions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submitter_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"),
                          nullable=False, index=True)
    framework_id = Column(UUID(as_uuid=True), ForeignKey("frameworks.id", ondelete="SET NULL"),
                          nullable=True, index=True)
    title = Column(String(255), nullable=False)
    topic = Column(String(255), nullable=True)
    level = Column(String(32), nullable=False, default="basic")
    content_markdown = Column(Text, nullable=False)
    notes = Column(Text, nullable=True)
    status = Column(Enum(ContributionStatus), nullable=False, default=ContributionStatus.pending, index=True)
    reviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    review_feedback = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc))
