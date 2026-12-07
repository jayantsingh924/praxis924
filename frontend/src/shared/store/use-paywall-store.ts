/*
 * Praxis924 — app-wide paywall visibility.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The api-client response interceptor flips this open on any 402
 * `subscription_required`, and a PaywallModal mounted in the dashboard layout
 * renders it — so a lapsed learner sees a paywall from anywhere, not a raw error.
 * Inert until SUBSCRIPTION_ENFORCED is on (the backend never returns 402 otherwise).
 */
import { create } from "zustand"

interface PaywallState {
  open: boolean
  show: () => void
  hide: () => void
}

export const usePaywallStore = create<PaywallState>((set) => ({
  open: false,
  show: () => set({ open: true }),
  hide: () => set({ open: false }),
}))
