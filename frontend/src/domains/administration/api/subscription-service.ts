/*
 * Praxis924 — subscription (recurring) client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Builds on payment-service's loadRazorpayScript. KEY_SECRET never reaches here;
 * activation is driven by the backend webhook, so the checkout handler just
 * re-fetches status rather than trusting the browser result.
 */
import { apiClient } from "@/shared/api/api-client"
import { loadRazorpayScript } from "./payment-service"

export type Plan = "monthly" | "yearly"

export interface SubscriptionStatus {
  plan: Plan | null
  status: string
  entitled: boolean
  trial_end: string | null
  current_period_end: string | null
  enforced: boolean
  price_monthly_display: string
  price_yearly_display: string
}

export interface CreateSubscriptionResponse {
  subscription_id: string
  key_id: string
  plan: Plan
}

export const subscriptionService = {
  getStatus: (): Promise<SubscriptionStatus> =>
    apiClient.get("/payments/subscription").then((r) => r.data),

  createSubscription: (plan: Plan): Promise<CreateSubscriptionResponse> =>
    apiClient.post("/payments/create-subscription", { plan }).then((r) => r.data),

  /** Cancel at cycle end — access is kept until current_period_end. Returns the
   *  refreshed status. */
  cancel: (): Promise<SubscriptionStatus> =>
    apiClient.post("/payments/subscription/cancel").then((r) => r.data),

  /** Load Checkout, create the subscription, open the modal, resolve when the
   *  sheet closes. Resolves `true` if the user completed checkout (status should
   *  be re-fetched — the webhook is what actually activates), `false` if dismissed. */
  async subscribe(plan: Plan, prefill?: { name?: string; email?: string }): Promise<boolean> {
    await loadRazorpayScript()
    const sub = await subscriptionService.createSubscription(plan)
    const Razorpay = (window as unknown as { Razorpay?: new (o: unknown) => { open: () => void } }).Razorpay
    if (!Razorpay) throw new Error("Razorpay Checkout failed to load.")

    return new Promise<boolean>((resolve) => {
      let completed = false
      const rzp = new Razorpay({
        key: sub.key_id,
        subscription_id: sub.subscription_id,
        name: "Praxis924",
        description: `${plan[0].toUpperCase()}${plan.slice(1)} subscription`,
        prefill,
        theme: { color: "#3fb984" },
        // Activation is webhook-driven; we only note that checkout finished.
        handler: () => { completed = true; resolve(true) },
        modal: { ondismiss: () => { if (!completed) resolve(false) } },
      })
      rzp.open()
    })
  },
}
