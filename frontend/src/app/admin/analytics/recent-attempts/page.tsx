/*
 * Praxis924 — admin: platform-wide recent exercise attempts
 * (admin-learning-kpi-drilldowns). The KPI → list workflow for "Exercise
 * accuracy" — individual attempt events across EVERY learner, newest first,
 * rendered via the shared AttemptCard (extended with an optional
 * learnerName slot so it can attribute an attempt across learners here,
 * while every existing per-learner usage stays visually unchanged).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { ArrowLeft, Loader2 } from "lucide-react"
import { AttemptCard } from "@/domains/identity/components/admin/attempt-card"
import {
  adminAnalyticsService, RecentAttemptRow,
} from "@/domains/administration/api/admin-analytics-service"
import { extractError } from "@/shared/api/errors"

const PAGE_SIZE = 30

export default function RecentAttemptsPage() {
  const [items, setItems] = useState<RecentAttemptRow[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    adminAnalyticsService
      .recentAttempts({ limit: PAGE_SIZE, offset: page * PAGE_SIZE })
      .then((d) => { if (active) { setItems(d.items); setTotal(d.total); setError(null) } })
      .catch((err) => { if (active) setError(extractError(err, "Failed to load recent attempts")) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page])

  return (
    <div className="space-y-6">
      <div>
        <Link href="/admin/analytics" className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to analytics
        </Link>
        <h1 className="text-2xl font-bold text-on-surface mt-3">Recent Exercise Attempts</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Every exercise attempt across all learners, newest first.
        </p>
      </div>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-24">
          <Loader2 className="w-7 h-7 text-primary animate-spin" />
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
          No exercise attempts recorded yet.
        </div>
      ) : (
        <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
          {items.map((row) => (
            <AttemptCard
              key={row.attempt_id}
              attempt={row}
              learnerName={row.learner_name}
              learnerHref={`/admin/users/${row.learner_id}`}
              showLesson
            />
          ))}
        </div>
      )}

      {total > PAGE_SIZE && (
        <div className="flex items-center justify-between text-sm text-on-surface-variant">
          <span>
            {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of {total}
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              className="px-3 py-1.5 rounded-md border border-[#3a4a40]/30 text-on-surface text-xs hover:border-primary/40 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              onClick={() => setPage((p) => p + 1)}
              disabled={(page + 1) * PAGE_SIZE >= total}
              className="px-3 py-1.5 rounded-md border border-[#3a4a40]/30 text-on-surface text-xs hover:border-primary/40 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
