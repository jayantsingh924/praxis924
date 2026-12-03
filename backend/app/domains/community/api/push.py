# Praxis924 — Web Push subscription management.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.domains.identity.models.user import User
from app.domains.community.repositories.push_subscription_repository import push_subscription_repository

router = APIRouter()


class SubscriptionKeys(BaseModel):
    p256dh: str
    auth: str


class SubscribeRequest(BaseModel):
    endpoint: str
    keys: SubscriptionKeys


class UnsubscribeRequest(BaseModel):
    endpoint: str


@router.get("/vapid-public-key")
def get_vapid_public_key():
    """Empty string when VAPID isn't configured — the frontend treats that as
    "push unavailable" and doesn't offer the opt-in toggle."""
    return {"public_key": settings.VAPID_PUBLIC_KEY}


@router.post("/subscribe")
def subscribe(
    payload: SubscribeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    push_subscription_repository.upsert(
        db, user_id=current_user.id, endpoint=payload.endpoint,
        p256dh=payload.keys.p256dh, auth=payload.keys.auth,
    )
    return {"ok": True}


@router.delete("/subscribe")
def unsubscribe(
    payload: UnsubscribeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    push_subscription_repository.delete_by_endpoint(db, user_id=current_user.id, endpoint=payload.endpoint)
    return {"ok": True}
