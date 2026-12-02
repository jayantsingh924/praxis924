# Praxis924 — public contact/feedback messages from the marketing site.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
import enum
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class ContactTopic(str, enum.Enum):
    general = "general"
    bug = "bug"
    content = "content"
    contribute = "contribute"
    partnership = "partnership"


class ContactStatus(str, enum.Enum):
    new = "new"
    handled = "handled"
    spam = "spam"


class ContactMessage(Base):
    """A message sent from the public contact form. Persisted first, emailed
    second: SMTP is best-effort (and a no-op without SMTP_HOST), so the row is
    the durable record — a message is never lost just because mail delivery is
    down or unconfigured."""
    __tablename__ = "contact_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Set when a logged-in user submits; NULL for anonymous visitors. SET NULL on
    # user delete so the message (and any thread of replies) survives the account.
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    topic = Column(Enum(ContactTopic), nullable=False, default=ContactTopic.general)
    message = Column(Text, nullable=False)
    status = Column(Enum(ContactStatus), nullable=False, default=ContactStatus.new, index=True)
    # Captured for abuse triage / rate limiting only. Nullable: behind a proxy
    # without the forwarding headers there's nothing trustworthy to record.
    ip_address = Column(String(64), nullable=True, index=True)
    user_agent = Column(String(512), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now(), index=True)
