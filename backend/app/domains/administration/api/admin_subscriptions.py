# Praxis924 — admin subscription & revenue management API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Read surface over the billing subsystem for the admin console: who is subscribed,
# in what state, and the money that has actually cleared (from recorded Razorpay
# `subscription.charged` payments). Razorpay remains the system of record for the
# subscription lifecycle — this reflects our mirror of it, it does not drive Razorpay.

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.domains.administration.models.subscription import STATUS_ACTIVE, STATUS_TRIALING, STATUS_CANCELLED, STATUS_PAST_DUE, STATUS_EXPIRED
from app.domains.identity.models.user import User
from app.domains.administration.repositories.subscription_repository import subscription_repository

router = APIRouter()


@router.get("")
def list_subscriptions(
    limit: int = 200,
    offset: int = 0,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Summary counts + revenue + a page of subscriptions (newest-updated first).
    One round trip so the admin dashboard renders without N calls."""
    counts = subscription_repository.count_by_status(db)
    revenue_paise = subscription_repository.total_revenue_paise(db, only_captured=True)
    rows = subscription_repository.list_with_users(db, limit=min(limit, 500), offset=offset)

    return {
        "summary": {
            "total": sum(counts.values()),
            "trialing": counts.get(STATUS_TRIALING, 0),
            "active": counts.get(STATUS_ACTIVE, 0),
            "cancelled": counts.get(STATUS_CANCELLED, 0),
            "past_due": counts.get(STATUS_PAST_DUE, 0),
            "expired": counts.get(STATUS_EXPIRED, 0),
            # Paying customers = active subscriptions (trials haven't paid yet).
            "paying": counts.get(STATUS_ACTIVE, 0),
            "revenue_captured_paise": revenue_paise,
            "revenue_captured_inr": round(revenue_paise / 100, 2),
        },
        "subscriptions": [
            {
                "user_id": str(sub.user_id) if sub.user_id else None,
                "full_name": user.full_name if user else None,
                "email": user.email if user else None,
                "plan": sub.plan,
                "status": sub.status,
                "trial_end": sub.trial_end,
                "current_period_end": sub.current_period_end,
                "razorpay_subscription_id": sub.razorpay_subscription_id,
                "updated_at": sub.updated_at,
            }
            for sub, user in rows
        ],
    }


@router.get("/{user_id}/payments")
def user_payments(
    user_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Transaction history for one learner — the individual Razorpay charges we
    recorded from webhooks."""
    payments = subscription_repository.list_payments_for_user(db, user_id)
    return {
        "payments": [
            {
                "razorpay_payment_id": p.razorpay_payment_id,
                "plan": p.plan,
                "amount_paise": p.amount,
                "amount_inr": round((p.amount or 0) / 100, 2),
                "currency": p.currency,
                "status": p.status,
                "created_at": p.created_at,
            }
            for p in payments
        ]
    }
