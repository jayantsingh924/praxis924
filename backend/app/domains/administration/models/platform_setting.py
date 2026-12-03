# Praxis924 — DB-backed platform settings (admin-controlled product switches).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, JSON, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.core.database import Base

# JSONB on Postgres (prod), plain JSON elsewhere (unit tests run on SQLite).
JSONColumn = JSON().with_variant(JSONB(), "postgresql")

# The only key today. Named rather than free-form so a typo cannot silently create a second,
# never-read setting that looks like it should be doing something.
RESEARCH_ENABLED_KEY = "research_enabled"


class PlatformSetting(Base):
    """One admin-controlled platform switch.

    Deliberately a narrow key/value table rather than a generic feature-flag service: there is
    one switch today, and a flag framework would be scaffolding for a requirement nobody has.
    A column on an existing table was the other option and was rejected because no table
    naturally owns "is research on" — bolting it onto `technologies` would read as convenience
    now and as a schema smell later.

    `updated_by` is recorded because enabling research has cost consequences at pack-build
    time (external fetches), so who flipped it is worth being able to ask.

    NB `server_default` is set on the boolean, not only in the migration. `create_all` (which
    runs on startup, before CD's migrations) would otherwise build a column with no DB default
    while Alembic builds one with a default — two different schemas from one model.
    """
    __tablename__ = "platform_settings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key = Column(String(64), nullable=False, unique=True, index=True)
    bool_value = Column(Boolean, nullable=False, default=False, server_default="false")
    # Present so a future non-boolean setting does not need a migration. Unused today.
    json_value = Column(JSONColumn, nullable=True)
    # SET NULL, not CASCADE: deleting an admin account must not erase the record that the
    # setting was changed — the audit value is in the change, not in the actor still existing.
    updated_by = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=func.now(), onupdate=lambda: datetime.now(timezone.utc),
    )
