# Praxis924 — DB access for learner subscriptions.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.domains.administration.models.subscription import Subscription
from app.domains.administration.models.subscription_payment import SubscriptionPayment
from app.domains.identity.models.user import User


class SubscriptionRepository:
    def get_by_user(self, db: Session, user_id: UUID) -> Optional[Subscription]:
        return db.query(Subscription).filter(Subscription.user_id == user_id).first()

    def get_by_razorpay_id(self, db: Session, razorpay_subscription_id: str) -> Optional[Subscription]:
        return (
            db.query(Subscription)
            .filter(Subscription.razorpay_subscription_id == razorpay_subscription_id)
            .first()
        )

    def create_trial(
        self, db: Session, *, user_id: UUID, status: str, trial_end: Optional[datetime]
    ) -> Subscription:
        row = Subscription(user_id=user_id, status=status, trial_end=trial_end)
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    def update(self, db: Session, row: Subscription, fields: dict) -> Subscription:
        for key, value in fields.items():
            setattr(row, key, value)
        db.commit()
        db.refresh(row)
        return row

    # ── Admin reads (subscriptions joined to their user) ─────────────────────
    def list_with_users(self, db: Session, *, limit: int = 200, offset: int = 0) -> list[tuple]:
        """(Subscription, User) rows newest-first. Left join so a subscription whose
        user was somehow removed still lists rather than vanishing."""
        return (
            db.query(Subscription, User)
            .outerjoin(User, User.id == Subscription.user_id)
            .order_by(Subscription.updated_at.desc())
            .limit(limit)
            .offset(offset)
            .all()
        )

    def count_by_status(self, db: Session) -> dict[str, int]:
        rows = db.query(Subscription.status, func.count(Subscription.id)).group_by(Subscription.status).all()
        return {status: count for status, count in rows}

    # ── Payments (transaction history) ───────────────────────────────────────
    def record_payment(self, db: Session, *, fields: dict) -> SubscriptionPayment:
        """Upsert one charge by razorpay_payment_id — a redelivered webhook updates
        the existing row instead of double-counting revenue."""
        pid = fields["razorpay_payment_id"]
        row = (
            db.query(SubscriptionPayment)
            .filter(SubscriptionPayment.razorpay_payment_id == pid)
            .first()
        )
        if not row:
            row = SubscriptionPayment(razorpay_payment_id=pid)
            db.add(row)
        for key, value in fields.items():
            setattr(row, key, value)
        db.commit()
        db.refresh(row)
        return row

    def list_payments_for_user(self, db: Session, user_id: UUID, *, limit: int = 100) -> list[SubscriptionPayment]:
        return (
            db.query(SubscriptionPayment)
            .filter(SubscriptionPayment.user_id == user_id)
            .order_by(SubscriptionPayment.created_at.desc())
            .limit(limit)
            .all()
        )

    def total_revenue_paise(self, db: Session, *, only_captured: bool = True) -> int:
        """Sum of charge amounts (paise). Tolerates user_id IS NULL — revenue survives
        a user deletion, so an inner join would understate it."""
        q = db.query(func.coalesce(func.sum(SubscriptionPayment.amount), 0))
        if only_captured:
            q = q.filter(SubscriptionPayment.status == "captured")
        return int(q.scalar() or 0)


subscription_repository = SubscriptionRepository()
