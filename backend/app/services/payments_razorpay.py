# Praxis924 — Razorpay Standard Checkout spike: server-side order + verify logic.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# SCOPE: this is an isolated, test-mode proof-of-concept (see
# docs/plans/razorpay-standard-checkout-spike.md). It proves the two server-side
# halves of Standard Checkout — create an order, and verify the signature Razorpay
# returns — and nothing more. It grants no entitlement and writes no payment row;
# wiring it to a subscription/plan model is the next step, deliberately not this one.
#
# The KEY_SECRET is used ONLY here, server-side. It signs nothing that leaves the
# backend and is never returned to a caller.

import hashlib
import hmac
import logging
from typing import Optional

from app.core.config import settings
from app.core.exceptions import ServiceUnavailableError, ValidationError

logger = logging.getLogger("Praxis924.Payments")

# Razorpay's floor for a live order. Below this the API rejects the call, so we
# reject earlier with a clear message rather than surfacing a raw gateway error.
_MIN_AMOUNT_PAISE = 100


def _client():
    """Build a Razorpay client on demand.

    The import is lazy on purpose: the `razorpay` SDK is a spike-only dependency,
    and importing it at module load would make the WHOLE backend fail to boot if
    the package isn't installed yet (main.py imports this router chain at startup).
    A lazy import keeps the app healthy and turns a missing dep into a clean 503 on
    the payment routes alone."""
    try:
        import razorpay  # noqa: PLC0415 - deliberately lazy; see docstring
    except ImportError as exc:  # pragma: no cover - depends on install state
        logger.error("razorpay SDK not installed: %s", exc)
        raise ServiceUnavailableError(
            "Payments are not available (razorpay SDK not installed)."
        )
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def create_order(amount: int, currency: str = "INR", receipt: Optional[str] = None) -> dict:
    """Create a Razorpay order and return the fields the browser needs to open
    Checkout. Amount is in paise (₹1 = 100). Raises ValidationError below the floor
    and ServiceUnavailableError if the gateway call fails (the operation persisted
    nothing, so it is safe to retry)."""
    if amount < _MIN_AMOUNT_PAISE:
        raise ValidationError(f"amount must be at least {_MIN_AMOUNT_PAISE} paise (₹1).")

    client = _client()
    try:
        order = client.order.create({
            "amount": amount,
            "currency": currency,
            "receipt": receipt,
            # payment_capture=1 → Razorpay auto-captures on success. For a spike
            # that keeps the flow one-step; a real integration may capture manually.
            "payment_capture": 1,
        })
    except Exception as exc:  # razorpay raises its own error types; treat any as upstream-down
        logger.error("Razorpay order.create failed: %s", exc)
        raise ServiceUnavailableError("Could not create a payment order. Please try again.")

    return {
        "order_id": order["id"],
        "amount": order["amount"],
        "currency": order["currency"],
        "key_id": settings.RAZORPAY_KEY_ID,
    }


# ── Subscriptions (recurring) ────────────────────────────────────────────────
# The recurring product on top of the one-time order flow above. Plans are created
# in the Razorpay dashboard; we reference them by id and create Subscriptions
# against them. Razorpay requires a total_count (number of billing cycles) — we set
# a long horizon so a subscription runs until explicitly cancelled.
_PLAN_IDS = {
    "monthly": lambda: settings.RAZORPAY_PLAN_ID_MONTHLY,
    "yearly": lambda: settings.RAZORPAY_PLAN_ID_YEARLY,
}
_TOTAL_COUNT = {"monthly": 120, "yearly": 10}   # ~10 years of cycles either way


def create_subscription(plan: str) -> dict:
    """Create a Razorpay Subscription for the given plan ('monthly'|'yearly') and
    return the id + publishable key for the browser. Raises ValidationError for an
    unknown/unconfigured plan and ServiceUnavailableError if the gateway call fails."""
    resolver = _PLAN_IDS.get(plan)
    plan_id = resolver() if resolver else None
    if not plan_id:
        raise ValidationError(f"Unknown or unconfigured plan: {plan!r}.")

    client = _client()
    try:
        sub = client.subscription.create({
            "plan_id": plan_id,
            "total_count": _TOTAL_COUNT.get(plan, 12),
            "customer_notify": 1,
        })
    except Exception as exc:
        logger.error("Razorpay subscription.create failed: %s", exc)
        raise ServiceUnavailableError("Could not start a subscription. Please try again.")

    return {"subscription_id": sub["id"], "key_id": settings.RAZORPAY_KEY_ID, "plan": plan}


def cancel_subscription(razorpay_subscription_id: str, *, at_cycle_end: bool = True) -> dict:
    """Cancel a Razorpay Subscription. `at_cycle_end=True` lets the learner keep the
    access they already paid for until the current period ends (Razorpay stops future
    charges and fires `subscription.cancelled` at cycle end); False cancels now.
    Raises ServiceUnavailableError if the gateway call fails (nothing was persisted
    locally yet, so the caller can surface a retryable error)."""
    client = _client()
    try:
        sub = client.subscription.cancel(
            razorpay_subscription_id, {"cancel_at_cycle_end": 1 if at_cycle_end else 0}
        )
    except Exception as exc:
        logger.error("Razorpay subscription.cancel failed for %s: %s", razorpay_subscription_id, exc)
        raise ServiceUnavailableError("Could not cancel the subscription. Please try again.")
    return {"subscription_id": sub.get("id", razorpay_subscription_id), "status": sub.get("status")}


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    """Verify a Razorpay webhook. Razorpay signs the EXACT raw request body with
    HMAC-SHA256 keyed by RAZORPAY_WEBHOOK_SECRET (a different secret from KEY_SECRET,
    set in the dashboard). We must hash the untouched bytes — re-serializing the JSON
    changes whitespace and breaks the digest. Constant-time compare, stdlib only."""
    if not settings.RAZORPAY_WEBHOOK_SECRET or not signature:
        return False
    expected = hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_signature(order_id: str, payment_id: str, signature: str) -> bool:
    """Verify a Standard Checkout payment signature.

    Razorpay signs `order_id + "|" + payment_id` with HMAC-SHA256 keyed by the
    KEY_SECRET. We recompute it and compare in CONSTANT TIME — a plain `==` on a
    secret-derived digest leaks a timing oracle. Done with stdlib (no SDK) so the
    security-critical check has no third-party surface."""
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
        f"{order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
