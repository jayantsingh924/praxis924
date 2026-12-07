/*
 * Praxis924 — admin subscriptions & revenue console.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Read-only view of the billing subsystem: status counts, captured revenue, the
 * subscriber table, and per-learner transaction history (fetched on expand).
 * Razorpay stays the system of record — this reflects our mirror, it does not
 * drive Razorpay.
 */
"use client"

import { Fragment, useEffect, useState } from "react"
import { Loader2, ChevronDown, ChevronRight, CreditCard } from "lucide-react"
import {
  adminSubscriptionService,
  type AdminSubscriptionsResponse,
  type AdminPayment,
} from "@/domains/administration/api/admin-subscription-service"

const STATUS_STYLES: Record<string, string> = {
  active: "bg-emerald-500/10 text-emerald-300 border-emerald-500/20",
  trialing: "bg-amber-500/10 text-amber-300 border-amber-500/20",
  cancelled: "bg-rose-500/10 text-rose-300 border-rose-500/20",
  past_due: "bg-orange-500/10 text-orange-300 border-orange-500/20",
  expired: "bg-zinc-500/10 text-zinc-300 border-zinc-500/20",
}

function fmtDate(iso: string | null): string {
  if (!iso) return "—"
  return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
}

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <p className="text-xs text-on-surface-variant">{label}</p>
      <p className="text-2xl font-bold text-on-surface mt-1">{value}</p>
    </div>
  )
}

export default function AdminSubscriptionsPage() {
  const [data, setData] = useState<AdminSubscriptionsResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [payments, setPayments] = useState<Record<string, AdminPayment[] | "loading">>({})

  useEffect(() => {
    adminSubscriptionService
      .list()
      .then(setData)
      .catch(() => setError("Could not load subscriptions."))
      .finally(() => setLoading(false))
  }, [])

  const toggle = async (userId: string | null) => {
    if (!userId) return
    if (expanded === userId) { setExpanded(null); return }
    setExpanded(userId)
    if (!payments[userId]) {
      setPayments((p) => ({ ...p, [userId]: "loading" }))
      try {
        const res = await adminSubscriptionService.payments(userId)
        setPayments((p) => ({ ...p, [userId]: res.payments }))
      } catch {
        setPayments((p) => ({ ...p, [userId]: [] }))
      }
    }
  }

  if (loading) {
    return <div className="flex items-center justify-center py-20"><Loader2 className="w-6 h-6 text-primary animate-spin" /></div>
  }
  if (error || !data) {
    return <div className="text-rose-300 text-sm">{error || "No data."}</div>
  }

  const s = data.summary

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
          <CreditCard className="w-6 h-6 text-primary" /> Subscriptions
        </h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Billing overview. Razorpay is the system of record; this mirrors it.
        </p>
      </div>

      {/* Summary cards */}
      <div className="grid gap-3 grid-cols-2 md:grid-cols-4">
        <StatCard label="Paying (active)" value={s.paying} />
        <StatCard label="Trialing" value={s.trialing} />
        <StatCard label="Cancelled" value={s.cancelled} />
        <StatCard label="Revenue (captured)" value={`₹${s.revenue_captured_inr.toLocaleString()}`} />
      </div>

      {/* Subscriber table */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-on-surface-variant border-b border-[#3a4a40]/20">
                <th className="px-4 py-3 font-medium">Learner</th>
                <th className="px-4 py-3 font-medium">Plan</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium whitespace-nowrap">Trial ends</th>
                <th className="px-4 py-3 font-medium whitespace-nowrap">Period ends</th>
                <th className="px-4 py-3 font-medium"></th>
              </tr>
            </thead>
            <tbody>
              {data.subscriptions.length === 0 && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-on-surface-variant">No subscriptions yet.</td></tr>
              )}
              {data.subscriptions.map((row, idx) => {
                const isOpen = expanded === row.user_id
                const rowPayments = row.user_id ? payments[row.user_id] : undefined
                return (
                  <Fragment key={row.user_id || `row-${idx}`}>
                    <tr
                      onClick={() => toggle(row.user_id)}
                      className="border-b border-[#3a4a40]/10 hover:bg-[#233029]/40 cursor-pointer"
                    >
                      <td className="px-4 py-3">
                        <div className="text-on-surface">{row.full_name || "—"}</div>
                        <div className="text-xs text-on-surface-variant">{row.email || row.user_id}</div>
                      </td>
                      <td className="px-4 py-3 text-on-surface-variant capitalize">{row.plan || "—"}</td>
                      <td className="px-4 py-3">
                        <span className={`inline-block rounded-full border px-2 py-0.5 text-xs capitalize ${STATUS_STYLES[row.status] || STATUS_STYLES.expired}`}>
                          {row.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-on-surface-variant whitespace-nowrap">{fmtDate(row.trial_end)}</td>
                      <td className="px-4 py-3 text-on-surface-variant whitespace-nowrap">{fmtDate(row.current_period_end)}</td>
                      <td className="px-4 py-3 text-on-surface-variant">
                        {isOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                      </td>
                    </tr>
                    {isOpen && (
                      <tr className="bg-[#0f1714]/40">
                        <td colSpan={6} className="px-4 py-3">
                          {rowPayments === "loading" || rowPayments === undefined ? (
                            <div className="flex items-center gap-2 text-xs text-on-surface-variant">
                              <Loader2 className="w-3.5 h-3.5 animate-spin" /> Loading transactions…
                            </div>
                          ) : rowPayments.length === 0 ? (
                            <p className="text-xs text-on-surface-variant">No transactions recorded.</p>
                          ) : (
                            <div className="space-y-1">
                              <p className="text-xs font-semibold text-on-surface-variant mb-2">Transactions</p>
                              {rowPayments.map((p) => (
                                <div key={p.razorpay_payment_id} className="flex items-center justify-between text-xs text-on-surface-variant border-b border-[#3a4a40]/10 py-1.5">
                                  <span className="font-mono">{p.razorpay_payment_id}</span>
                                  <span className="capitalize">{p.status || "—"}</span>
                                  <span className="whitespace-nowrap">{fmtDate(p.created_at)}</span>
                                  <span className="font-semibold text-on-surface">₹{p.amount_inr.toLocaleString()}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </td>
                      </tr>
                    )}
                  </Fragment>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
