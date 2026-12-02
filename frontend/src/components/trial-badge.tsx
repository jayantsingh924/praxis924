/*
 * Praxis924 — small "trial: N days left" pill in the header.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Renders NOTHING unless enforcement is on AND the learner is trialing — so while
 * SUBSCRIPTION_ENFORCED is off (the default) it is invisible. One status fetch per
 * mount, fail-silent.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Clock } from "lucide-react"
import { subscriptionService, type SubscriptionStatus } from "../services/subscription-service"

function daysLeft(trialEnd: string | null): number | null {
  if (!trialEnd) return null
  const ms = new Date(trialEnd).getTime() - Date.now()
  return ms <= 0 ? 0 : Math.ceil(ms / 86_400_000)
}

export function TrialBadge() {
  const router = useRouter()
  const [status, setStatus] = useState<SubscriptionStatus | null>(null)

  useEffect(() => {
    subscriptionService.getStatus().then(setStatus).catch(() => {})
  }, [])

  if (!status || !status.enforced || status.status !== "trialing") return null
  const left = daysLeft(status.trial_end)
  if (left === null) return null

  return (
    <button
      onClick={() => router.push("/billing")}
      title="Manage subscription"
      className="hidden sm:flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold bg-amber-500/10 text-amber-300 border border-amber-500/20 hover:bg-amber-500/20 transition-colors"
    >
      <Clock className="w-3.5 h-3.5" />
      {left === 0 ? "Trial ended" : `Trial: ${left}d left`}
    </button>
  )
}
