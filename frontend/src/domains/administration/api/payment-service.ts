/*
 * Praxis924 — Razorpay Standard Checkout spike: browser-side client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Loads the hosted Checkout script, asks the backend to create an order, and posts
 * the returned handshake back for server-side signature verification. The KEY_SECRET
 * lives only on the server — this file never sees it. NEXT_PUBLIC_RAZORPAY_KEY_ID is
 * a fallback for the (publishable) key; create-order also returns it.
 */
import { apiClient } from "@/shared/api/api-client"

const CHECKOUT_SRC = "https://checkout.razorpay.com/v1/checkout.js"

export interface CreateOrderResponse {
  order_id: string
  amount: number
  currency: string
  key_id: string
}

export interface VerifyPaymentResponse {
  verified: boolean
  order_id: string
  payment_id: string
}

// The three fields Razorpay Checkout hands to the success handler.
export interface RazorpayHandshake {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}

/** Inject checkout.js once and resolve when it's ready. Idempotent — a second call
 *  reuses the in-flight/loaded script instead of adding another tag. */
export function loadRazorpayScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (typeof window === "undefined") {
      reject(new Error("Razorpay Checkout can only load in the browser."))
      return
    }
    if ((window as unknown as { Razorpay?: unknown }).Razorpay) {
      resolve()
      return
    }
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${CHECKOUT_SRC}"]`)
    if (existing) {
      existing.addEventListener("load", () => resolve())
      existing.addEventListener("error", () => reject(new Error("Failed to load Razorpay Checkout.")))
      return
    }
    const script = document.createElement("script")
    script.src = CHECKOUT_SRC
    script.async = true
    script.onload = () => resolve()
    script.onerror = () => reject(new Error("Failed to load Razorpay Checkout."))
    document.body.appendChild(script)
  })
}

export const paymentService = {
  createOrder: (amount: number, currency = "INR", receipt?: string): Promise<CreateOrderResponse> =>
    apiClient
      .post("/payments/create-order", { amount, currency, receipt })
      .then((r) => r.data),

  verifyPayment: (handshake: RazorpayHandshake): Promise<VerifyPaymentResponse> =>
    apiClient.post("/payments/verify-payment", handshake).then((r) => r.data),
}
