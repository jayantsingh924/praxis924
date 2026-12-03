# Praxis924 — append-only audit log of Lucy (AI Teacher chat) interactions.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.core.database import Base

# JSONB on Postgres (prod), plain JSON elsewhere (unit tests run on SQLite).
JSONColumn = JSON().with_variant(JSONB(), "postgresql")


class ChatAuditLog(Base):
    """One row per completed Lucy AI turn. Flat `type` + `payload` shape (same
    pattern as `notification.py`) so new payload shapes don't need a migration.
    Append-only by convention — no update method exists on the repository;
    rows are only ever created or deleted (via the learner's own GDPR
    data-deletion flow)."""
    __tablename__ = "chat_audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(50), nullable=False)
    payload = Column(JSONColumn, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), nullable=False, index=True)
