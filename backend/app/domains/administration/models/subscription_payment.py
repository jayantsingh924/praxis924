# Praxis924 — a single recorded subscription charge (revenue/transaction history).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# One row per Razorpay payment we observe on a `subscription.charged` webhook. This is
# a HISTORICAL record: it outlives the learner it belonged to (user_id is nullable +
# ON DELETE SET NULL), so deleting a user never erases the revenue they generated —
# the same "an attempt outlives the content" posture as exercise_attempts (CLAUDE.md).
# Business identity is `razorpay_payment_id` (unique): a redelivered webhook upserts
# the same row rather than double-counting.

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class SubscriptionPayment(Base):
    __tablename__ = "subscription_payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Nullable + SET NULL: revenue history survives a user deletion. Any aggregate
    # over this table must tolerate user_id IS NULL.
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # Idempotency key — the same Razorpay payment id never inserts twice.
    razorpay_payment_id = Column(String, nullable=False, unique=True, index=True)
    razorpay_subscription_id = Column(String, nullable=True, index=True)
    plan = Column(String, nullable=True)                 # monthly | yearly at charge time
    amount = Column(Integer, nullable=False, default=0, server_default="0")  # paise
    currency = Column(String, nullable=False, default="INR", server_default="INR")
    status = Column(String, nullable=True)               # captured | authorized | failed | ...

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
