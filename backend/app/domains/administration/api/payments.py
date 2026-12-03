# Praxis924 — Razorpay Standard Checkout spike: create-order + verify-payment API.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# Both routes are login-gated (get_current_user) so orders are attributed to a real
# account and abuse is bounded by auth, and both are INERT unless the spike is
# enabled (test keys present AND non-production) — see settings.payments_spike_enabled.

import json
import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import AppException, ServiceUnavailableError, ValidationError
from app.domains.identity.models.user import User
from app.domains.administration.schemas.payment import CreateOrderRequest, CreateOrderResponse, VerifyPaymentRequest, VerifyPaymentResponse
from app.domains.administration.schemas.subscription import CreateSubscriptionRequest, CreateSubscriptionResponse, SubscriptionStatusResponse
from app.integrations.payments import payments_razorpay
from app.domains.administration.services import subscription_service

logger = logging.getLogger("Praxis924.Payments")

router = APIRouter()


def _ensure_enabled() -> None:
    """Refuse to serve unless the spike is configured and out of production.
    503 (not 404) so a misconfiguration reads as 'temporarily unavailable, retry
    after setup', consistent with the other dev-fallback upstreams."""
    if not settings.payments_spike_enabled:
        raise ServiceUnavailableError("Payments are not enabled in this environment.")


@router.post("/create-order", response_model=CreateOrderResponse)
def create_order(
    payload: CreateOrderRequest,
    _user: User = Depends(get_current_user),
):
    """Open a Razorpay order for the given amount (paise) and return the fields the
    browser needs to launch Checkout. Auth failures are a 401 from the dependency;
    amount-too-small is a 422; a gateway failure is a 503 (nothing was persisted)."""
    _ensure_enabled()
    order = payments_razorpay.create_order(
        amount=payload.amount,
        currency=payload.currency,
        receipt=payload.receipt,
    )
    return CreateOrderResponse(**order)


@router.post("/verify-payment", response_model=VerifyPaymentResponse)
def verify_payment(
    payload: VerifyPaymentRequest,
    _user: User = Depends(get_current_user),
):
    """Verify the signature Razorpay Checkout returned. A mismatch is a hard 422 and
    the payment is treated as UNVERIFIED — never as paid. (Pydantic already rejects
    missing/empty fields with a 422 before we get here.)"""
    _ensure_enabled()
    ok = payments_razorpay.verify_signature(
        order_id=payload.razorpay_order_id,
        payment_id=payload.razorpay_payment_id,
        signature=payload.razorpay_signature,
    )
    if not ok:
        # Log the ids (never the signature/secret) so a failed verify is traceable.
        logger.warning(
            "Razorpay signature mismatch for order=%s payment=%s",
            payload.razorpay_order_id, payload.razorpay_payment_id,
        )
        raise ValidationError("Payment signature verification failed.")

    return VerifyPaymentResponse(
        verified=True,
        order_id=payload.razorpay_order_id,
        payment_id=payload.razorpay_payment_id,
    )


# ── Subscriptions (recurring) ────────────────────────────────────────────────

def _ensure_subscriptions_enabled() -> None:
    if not settings.subscription_billing_enabled:
        raise ServiceUnavailableError("Subscriptions are not enabled in this environment.")


@router.post("/create-subscription", response_model=CreateSubscriptionResponse)
def create_subscription(
    payload: CreateSubscriptionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a Razorpay subscription for the authenticated learner against the
    chosen plan. Status is not granted here — the webhook activates it."""
    _ensure_subscriptions_enabled()
    result = subscription_service.create_subscription(db, user, payload.plan)
    return CreateSubscriptionResponse(**result)


@router.post("/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    """Razorpay subscription lifecycle webhook. The RAW body is signature-verified
    (HMAC over the exact bytes) BEFORE the event is trusted — this is the source of
    truth for subscription status, not any browser callback. Returns 200 on accept,
    400 on a bad/absent signature. No auth: the signature IS the authentication."""
    _ensure_subscriptions_enabled()
    raw = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    if not payments_razorpay.verify_webhook_signature(raw, signature):
        logger.warning("Razorpay webhook rejected: bad signature")
        raise AppException("INVALID_WEBHOOK_SIGNATURE", "Invalid webhook signature.", status_code=400)
    try:
        event = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise AppException("MALFORMED_WEBHOOK", "Malformed webhook body.", status_code=400)
    subscription_service.apply_webhook_event(db, event)
    return {"status": "ok"}


@router.post("/subscription/cancel", response_model=SubscriptionStatusResponse)
def cancel_my_subscription(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancel the current learner's subscription at cycle end. Access is kept until
    the paid period ends (see is_entitled), so this never instantly revokes time the
    learner paid for. Returns the refreshed status."""
    _ensure_subscriptions_enabled()
    subscription_service.cancel_subscription(db, user)
    return _status_response(db, user)


@router.get("/subscription", response_model=SubscriptionStatusResponse)
def my_subscription(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The current learner's subscription status — plan, status, trial/period ends,
    the computed `entitled` verdict, and whether enforcement is on (so the client can
    hide billing UI entirely when it's off)."""
    return _status_response(db, user)


def _status_response(db: Session, user: User) -> SubscriptionStatusResponse:
    row = subscription_service.status_for(db, user)
    return SubscriptionStatusResponse(
        plan=row.plan if row else None,
        status=row.status if row else "none",
        entitled=subscription_service.is_entitled(db, user),
        trial_end=row.trial_end if row else None,
        current_period_end=row.current_period_end if row else None,
        enforced=settings.SUBSCRIPTION_ENFORCED,
        price_monthly_display=settings.SUBSCRIPTION_PRICE_MONTHLY_DISPLAY,
        price_yearly_display=settings.SUBSCRIPTION_PRICE_YEARLY_DISPLAY,
    )
