# Praxis924 — DB access for learner subscriptions.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.subscription import Subscription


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


subscription_repository = SubscriptionRepository()
