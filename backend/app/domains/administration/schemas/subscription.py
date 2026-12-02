# Praxis924 — subscription API request/response schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel

PlanLiteral = Literal["monthly", "yearly"]


class CreateSubscriptionRequest(BaseModel):
    plan: PlanLiteral


class CreateSubscriptionResponse(BaseModel):
    subscription_id: str
    # Publishable key for the browser to open Checkout — never the secret.
    key_id: str
    plan: PlanLiteral


class SubscriptionStatusResponse(BaseModel):
    """What the UI needs to render a trial countdown / active badge / paywall.
    `entitled` is the computed verdict so the client doesn't re-derive the rule."""
    plan: Optional[PlanLiteral] = None
    status: str
    entitled: bool
    trial_end: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    # False when SUBSCRIPTION_ENFORCED is off — the client can hide billing UI entirely.
    enforced: bool
    # Display-only price strings (from config; the Razorpay Plan holds the real amount).
    price_monthly_display: str = ""
    price_yearly_display: str = ""
