# Praxis924 — learner subscription (one row per learner: trial → paid lifecycle).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base

# Plans (business identity is the string, mapped to a Razorpay Plan id in config).
PLAN_MONTHLY = "monthly"
PLAN_YEARLY = "yearly"

# Lifecycle statuses. Stored as strings (schema-standardization house style —
# enums→strings, see CLAUDE.md) rather than a DB enum so adding a status later
# needs no migration.
STATUS_TRIALING = "trialing"
STATUS_ACTIVE = "active"
STATUS_PAST_DUE = "past_due"
STATUS_CANCELLED = "cancelled"
STATUS_EXPIRED = "expired"

# The two statuses that grant access (subject to trial_end for trialing).
ENTITLING_STATUSES = frozenset({STATUS_TRIALING, STATUS_ACTIVE})


class Subscription(Base):
    """A learner's single subscription record. One row per user (unique user_id):
    re-subscribing after a lapse updates this row rather than inserting a new one.
    `razorpay_subscription_id` is null during the app-side trial (no Razorpay object
    exists until the learner actually subscribes)."""
    __tablename__ = "subscriptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    # Null until the learner subscribes; set from the Razorpay Subscriptions API.
    razorpay_subscription_id = Column(String, nullable=True, index=True)
    plan = Column(String, nullable=True)              # monthly | yearly (null during trial)
    status = Column(String, nullable=False, default=STATUS_TRIALING, server_default=STATUS_TRIALING)
    trial_end = Column(DateTime(timezone=True), nullable=True)
    current_period_end = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )
