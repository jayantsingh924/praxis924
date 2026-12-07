/*
 * Praxis924 — admin subscription & revenue API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Read-only view over the billing subsystem for the admin console. Razorpay stays
 * the system of record for the subscription lifecycle; this reflects our mirror.
 */
import { apiClient } from "@/shared/api/api-client"

export interface SubscriptionSummary {
  total: number
  trialing: number
  active: number
  cancelled: number
  past_due: number
  expired: number
  paying: number
  revenue_captured_paise: number
  revenue_captured_inr: number
}

export interface AdminSubscriptionRow {
  user_id: string | null
  full_name: string | null
  email: string | null
  plan: string | null
  status: string
  trial_end: string | null
  current_period_end: string | null
  razorpay_subscription_id: string | null
  updated_at: string | null
}

export interface AdminSubscriptionsResponse {
  summary: SubscriptionSummary
  subscriptions: AdminSubscriptionRow[]
}

export interface AdminPayment {
  razorpay_payment_id: string
  plan: string | null
  amount_paise: number
  amount_inr: number
  currency: string
  status: string | null
  created_at: string
}

export const adminSubscriptionService = {
  list: (limit = 200, offset = 0): Promise<AdminSubscriptionsResponse> =>
    apiClient
      .get("/admin/subscriptions", { params: { limit, offset } })
      .then((r) => r.data),

  payments: (userId: string): Promise<{ payments: AdminPayment[] }> =>
    apiClient.get(`/admin/subscriptions/${userId}/payments`).then((r) => r.data),
}
