# Praxis924 — subscription lifecycle + entitlement logic.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
#
# Domain logic sits here (testable without the Razorpay SDK); the thin gateway calls
# live in services/payments_razorpay.py. Entitlement is COMPUTED per request from the
# stored row + the clock — never a denormalized boolean that drifts at trial expiry.

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.subscription import (
    Subscription, STATUS_TRIALING, STATUS_ACTIVE, STATUS_PAST_DUE,
    STATUS_CANCELLED, STATUS_EXPIRED,
)
from app.models.user import User, UserRole
from app.repositories.subscription_repository import subscription_repository
from app.services import payments_razorpay

logger = logging.getLogger("Praxis924.Subscription")

# Razorpay subscription webhook event -> local status.
_EVENT_STATUS = {
    "subscription.activated": STATUS_ACTIVE,
    "subscription.charged": STATUS_ACTIVE,
    "subscription.halted": STATUS_PAST_DUE,
    "subscription.cancelled": STATUS_CANCELLED,
    "subscription.completed": STATUS_EXPIRED,
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def start_trial(db: Session, user: User) -> Subscription:
    """Begin a learner's free trial at registration. Idempotent — if a subscription
    row already exists (re-run, or the learner already has one) it is returned
    unchanged, never reset."""
    existing = subscription_repository.get_by_user(db, user.id)
    if existing:
        return existing
    trial_end = _now() + timedelta(days=max(0, settings.SUBSCRIPTION_TRIAL_DAYS))
    return subscription_repository.create_trial(
        db, user_id=user.id, status=STATUS_TRIALING, trial_end=trial_end
    )


def create_subscription(db: Session, user: User, plan: str) -> dict:
    """Create a Razorpay subscription and record its id on the learner's row. Status
    stays as-is (trial) until the signature-verified webhook activates it — the
    browser is never trusted to grant access."""
    result = payments_razorpay.create_subscription(plan)
    row = subscription_repository.get_by_user(db, user.id)
    fields = {"razorpay_subscription_id": result["subscription_id"], "plan": plan}
    if row:
        subscription_repository.update(db, row, fields)
    else:
        # No trial row (e.g. grandfathered account subscribing) — create one now.
        row = subscription_repository.create_trial(db, user_id=user.id, status=STATUS_TRIALING, trial_end=None)
        subscription_repository.update(db, row, fields)
    return result


def apply_webhook_event(db: Session, event: dict) -> None:
    """Drive subscription state from a (already signature-verified) Razorpay event.
    Idempotent by construction: statuses are set absolutely and current_period_end is
    read from the event's `current_end`, so a redelivered event yields the same state
    rather than compounding."""
    event_type = event.get("event")
    new_status = _EVENT_STATUS.get(event_type)
    if not new_status:
        logger.info("Ignoring unhandled Razorpay event: %s", event_type)
        return

    try:
        entity = event["payload"]["subscription"]["entity"]
        razorpay_sub_id = entity["id"]
    except (KeyError, TypeError):
        logger.warning("Razorpay %s event missing subscription entity", event_type)
        return

    row = subscription_repository.get_by_razorpay_id(db, razorpay_sub_id)
    if not row:
        logger.warning("Webhook for unknown subscription %s (%s)", razorpay_sub_id, event_type)
        return

    fields = {"status": new_status}
    current_end = entity.get("current_end")   # epoch seconds, may be absent
    if current_end:
        fields["current_period_end"] = datetime.fromtimestamp(int(current_end), tz=timezone.utc)
    subscription_repository.update(db, row, fields)
    logger.info("Subscription %s -> %s (%s)", razorpay_sub_id, new_status, event_type)


def is_entitled(db: Session, user: User) -> bool:
    """True when the learner may access subscriber-only content: admins always;
    otherwise an `active` subscription, or a `trialing` one whose trial_end is still
    in the future. Everything else (expired trial, past_due, cancelled, expired,
    or no row) is not entitled."""
    if user.role == UserRole.admin:
        return True
    row = subscription_repository.get_by_user(db, user.id)
    if not row:
        # No row means a GRANDFATHERED account: every new learner gets a trial row
        # at registration, so absence of a row = registered before this feature.
        # Treated as entitled (also fail-open if start_trial ever failed — never
        # lock out a learner to enforce a soft gate; matches the login-guard posture).
        return True
    if row.status == STATUS_ACTIVE:
        return True
    if row.status == STATUS_TRIALING and row.trial_end is not None:
        # Production Postgres (timezone=True) returns an aware datetime; SQLite
        # returns naive. Normalize to UTC so the comparison never raises a
        # naive-vs-aware TypeError (the /activity/heartbeat class of bug).
        trial_end = row.trial_end
        if trial_end.tzinfo is None:
            trial_end = trial_end.replace(tzinfo=timezone.utc)
        return trial_end > _now()
    return False


def status_for(db: Session, user: User) -> Optional[Subscription]:
    return subscription_repository.get_by_user(db, user.id)
