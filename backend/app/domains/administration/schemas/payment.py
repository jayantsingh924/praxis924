# Praxis924 — Razorpay Standard Checkout spike: request/response schemas.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.

from typing import Optional
from pydantic import BaseModel, Field


class CreateOrderRequest(BaseModel):
    """Client asks the server to open a Razorpay order. Amount is in the smallest
    currency unit (paise for INR) — Razorpay's convention, so ₹1 = 100. The server
    is the only place amount is trusted; a real product would derive it from a
    plan/price row, not accept it from the client. This is a spike, so the amount
    is client-supplied but still floor-validated server-side."""
    amount: int = Field(..., ge=100, description="Amount in paise (min 100 = ₹1).")
    currency: str = Field(default="INR", max_length=3)
    receipt: Optional[str] = Field(default=None, max_length=40, description="Your reference id.")


class CreateOrderResponse(BaseModel):
    order_id: str
    amount: int
    currency: str
    # key_id is the PUBLISHABLE key — safe to return so the browser can init
    # Checkout without a second env round-trip. The SECRET never appears here.
    key_id: str


class VerifyPaymentRequest(BaseModel):
    """The three fields Razorpay Checkout hands back on a successful payment."""
    razorpay_order_id: str = Field(..., min_length=1)
    razorpay_payment_id: str = Field(..., min_length=1)
    razorpay_signature: str = Field(..., min_length=1)


class VerifyPaymentResponse(BaseModel):
    verified: bool
    order_id: str
    payment_id: str
