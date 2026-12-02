# Praxis924 — Mentor OS Observe log (LearnerEvent). Append-only.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The Observe Engine backbone (ADR 0020, Constitution §9.2). An **append-only** log of
learner events that Mentor OS emits and the Lucy delivery layer consumes. Immutable —
never edited or deleted (north-star #2, "everything is an event"). Keyed off the learner
spine (`user_id` + optional `skill_id`/`lesson_id`) — never a parallel learner store
(north-star #1).

`skill_id`/`lesson_id` are plain UUIDs (no FK) on purpose: an event is a historical record;
a later delete of the referenced skill/lesson must not mutate the event. `mode` = 'ambient'
(free presence) | 'push' (Restraint-gated). Written only via `mentor_events.emit`.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, func
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.core.database import Base

JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class LearnerEvent(Base):
    __tablename__ = "learner_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    skill_id = Column(UUID(as_uuid=True), nullable=True, index=True)   # plain ref — event stays immutable
    lesson_id = Column(UUID(as_uuid=True), nullable=True)
    event_type = Column(String(40), nullable=False, index=True)
    mode = Column(String(10), nullable=False, default="push")          # 'ambient' | 'push'
    payload = Column(JSONColumn, nullable=True)
    engine_version = Column(String(40), nullable=True)
    occurred_at = Column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc), server_default=func.now(), index=True,
    )
