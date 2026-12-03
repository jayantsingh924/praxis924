# Praxis924 — learner activity tracking (login sessions + per-lesson time spent).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base

# A session with no heartbeat in this long is treated as "gone dark" rather
# than genuinely still online, even if it was never explicitly logged out of.
ONLINE_WINDOW_SECONDS = 90


class UserSession(Base):
    """One row per login. last_seen_at is the wall-clock time of the last
    heartbeat received (used only to detect "online now"); ended_at is set on
    explicit logout. active_seconds is a separately-accumulated counter — each
    heartbeat adds the (capped) time since the previous one — so a tab left
    open but hidden/idle for hours doesn't get counted as active time just
    because a single heartbeat eventually arrives. Reported session duration
    should use active_seconds, not (last_seen_at - login_at)."""
    __tablename__ = "user_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    login_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), nullable=False, index=True)
    last_seen_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), nullable=False)
    active_seconds = Column(Integer, nullable=False, default=0)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(512), nullable=True)


class LessonTimeSpent(Base):
    """Accumulated time-on-page per (learner, lesson), built up from heartbeats
    sent by the lesson viewer while it's the active tab."""
    __tablename__ = "lesson_time_spent"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id = Column(UUID(as_uuid=True), ForeignKey("content_items.id", ondelete="CASCADE"), nullable=False, index=True)
    total_seconds = Column(Integer, nullable=False, default=0)
    last_heartbeat_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_time_user_lesson"),
    )
