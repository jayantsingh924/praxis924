/*
 * Praxis924 — subscription / billing page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Plan choice + trial countdown + subscribe. Activation is webhook-driven, so after
 * checkout we re-fetch status rather than trusting the browser result. Test-mode
 * while SUBSCRIPTION_ENFORCED / Razorpay test keys are in play.
 */
"use client"

import { useEffect, useState } from "react"
import { CheckCircle2, Clock, Info, Loader2, Sparkles } from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import {
  subscriptionService,
  type Plan,
  type SubscriptionStatus,
} from "@/domains/administration/api/subscription-service"

const PLANS: { id: Plan; label: string; blurb: string }[] = [
  { id: "monthly", label: "Monthly", blurb: "Billed every month. Cancel anytime." },
  { id: "yearly", label: "Yearly", blurb: "Billed yearly — best value." },
]

function daysLeft(trialEnd: string | null): number | null {
  if (!trialEnd) return null
  const ms = new Date(trialEnd).getTime() - Date.now()
  return ms <= 0 ? 0 : Math.ceil(ms / 86_400_000)
}

export default function BillingPage() {
  const user = useAuthStore((s) => s.user)
  const [status, setStatus] = useState<SubscriptionStatus | null>(null)
  const [plan, setPlan] = useState<Plan>("yearly")
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<{ kind: "ok" | "err"; text: string } | null>(null)

  const load = () => subscriptionService.getStatus().then(setStatus).catch(() => setStatus(null))
  useEffect(() => { load() }, [])

  const subscribe = async () => {
    setBusy(true)
    setMessage(null)
    try {
      const done = await subscriptionService.subscribe(plan, {
        name: user?.full_name,
        email: user?.email,
      })
      if (done) {
        setMessage({ kind: "ok", text: "Payment received — activating your subscription…" })
        // Webhook activates it; re-fetch a moment later to reflect the new status.
        setTimeout(load, 2500)
      }
    } catch (err) {
      const resp = (err as { response?: { data?: { error?: { message?: string } } } })?.response
      setMessage({ kind: "err", text: resp?.data?.error?.message || "Could not start checkout." })
    } finally {
      setBusy(false)
    }
  }

  const cancel = async () => {
    if (!window.confirm("Cancel your subscription? You'll keep access until the end of the current billing period.")) return
    setBusy(true)
    setMessage(null)
    try {
      const next = await subscriptionService.cancel()
      setStatus(next)
      setMessage({ kind: "ok", text: "Subscription cancelled — access continues until your paid period ends." })
    } catch (err) {
      const resp = (err as { response?: { data?: { error?: { message?: string } } } })?.response
      setMessage({ kind: "err", text: resp?.data?.error?.message || "Could not cancel. Please try again." })
    } finally {
      setBusy(false)
    }
  }

  const isActive = status?.status === "active"
  const isCancelled = status?.status === "cancelled"
  const trialDays = daysLeft(status?.trial_end ?? null)
  const periodEnd = status?.current_period_end
    ? new Date(status.current_period_end).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
    : null
  const priceFor = (p: Plan): string =>
    p === "monthly" ? status?.price_monthly_display ?? "" : status?.price_yearly_display ?? ""

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Subscription</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Full curriculum, practice, coding challenges, and Lucy.
        </p>
      </div>

      {/* Current status */}
      {status && (
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 flex items-center gap-3">
          {isActive ? (
            <><CheckCircle2 className="w-5 h-5 text-emerald-300" />
              <span className="text-sm text-on-surface">
                Active {status.plan ? `(${status.plan})` : ""} subscription.
              </span></>
          ) : status.status === "trialing" ? (
            <><Clock className="w-5 h-5 text-amber-300" />
              <span className="text-sm text-on-surface">
                {trialDays === 0 ? "Your trial has ended." : `Free trial — ${trialDays} day${trialDays === 1 ? "" : "s"} left.`}
              </span></>
          ) : isCancelled ? (
            <><Clock className="w-5 h-5 text-amber-300" />
              <span className="text-sm text-on-surface">
                Cancelled{periodEnd ? ` — access until ${periodEnd}` : "."}
              </span></>
          ) : (
            <><Sparkles className="w-5 h-5 text-primary" />
              <span className="text-sm text-on-surface capitalize">{status.status}</span></>
          )}
        </div>
      )}

      {!status?.enforced && (
        <div className="flex items-start gap-2 rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-amber-200 text-xs">
          <Info className="w-4 h-4 shrink-0 mt-0.5" />
          <span>Subscriptions are in <strong>test mode</strong> and not currently enforced — this is a preview of the billing flow.</span>
        </div>
      )}

      {/* Plan choice */}
      <div className="grid gap-3 sm:grid-cols-2">
        {PLANS.map((p) => (
          <button
            key={p.id}
            onClick={() => setPlan(p.id)}
            className={`text-left rounded-xl p-4 border transition-all ${
              plan === p.id
                ? "border-primary bg-primary/5"
                : "border-[#3a4a40]/20 bg-[#18221d] hover:border-primary/40"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-bold text-on-surface">{p.label}</span>
              {plan === p.id && <CheckCircle2 className="w-4 h-4 text-primary" />}
            </div>
            {priceFor(p.id) && (
              <p className="text-sm font-semibold text-primary mt-1">{priceFor(p.id)}</p>
            )}
            <p className="text-xs text-on-surface-variant mt-1">{p.blurb}</p>
          </button>
        ))}
      </div>

      <button
        onClick={subscribe}
        disabled={busy || isActive}
        className="w-full flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 font-semibold text-black hover:bg-primary/90 disabled:opacity-60 transition-colors"
      >
        {busy ? <><Loader2 className="w-4 h-4 animate-spin" /> Processing…</>
          : isActive ? "You're subscribed"
          : `Subscribe — ${plan}`}
      </button>

      {isActive && (
        <button
          onClick={cancel}
          disabled={busy}
          className="w-full rounded-lg border border-[#3a4a40]/30 px-4 py-2 text-sm text-on-surface-variant hover:text-rose-300 hover:border-rose-400/40 disabled:opacity-60 transition-colors"
        >
          Cancel subscription
        </button>
      )}

      {message && (
        <div className={`text-sm ${message.kind === "ok" ? "text-emerald-300" : "text-rose-300"}`}>
          {message.text}
        </div>
      )}
    </div>
  )
}
