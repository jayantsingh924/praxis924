# Praxis924 — in-app notifications (e.g. "X started following you").
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.core.database import Base

# JSONB on Postgres (prod), plain JSON elsewhere (unit tests run on SQLite).
JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class Notification(Base):
    """One row per notification delivered to a user. A flat `type` + `payload`
    shape (rather than a table per notification kind) so new kinds don't need a
    migration — only `type`/`payload` change."""
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    type = Column(String(50), nullable=False)
    payload = Column(JSONColumn, nullable=False, default=dict)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), nullable=False, index=True)
