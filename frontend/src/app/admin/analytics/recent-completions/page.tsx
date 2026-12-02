/*
 * Praxis924 — admin: platform-wide recent lesson completions
 * (admin-learning-kpi-drilldowns). The KPI → list workflow for
 * "Completions" — individual completion events across EVERY learner,
 * newest first. Mirrors active-learners/page.tsx's structure exactly.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { ArrowLeft, BookOpenCheck, Loader2, User as UserIcon } from "lucide-react"
import {
  adminAnalyticsService, RecentCompletionRow,
} from "../../../../services/admin-analytics-service"
import { extractError } from "../../../../services/admin-service"
import { parseUtc } from "../../../../utils/date"

const PAGE_SIZE = 30

/** Short relative time — "12m ago", "3h ago", "2d ago" — same helper as
 * active-learners/page.tsx (kept local rather than shared, matching that
 * page's own precedent). */
function timeAgo(iso: string): string {
  const seconds = Math.floor((Date.now() - parseUtc(iso).getTime()) / 1000)
  if (seconds < 60) return "just now"
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  return `${Math.floor(seconds / 86400)}d ago`
}

export default function RecentCompletionsPage() {
  const [items, setItems] = useState<RecentCompletionRow[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    adminAnalyticsService
      .recentCompletions({ limit: PAGE_SIZE, offset: page * PAGE_SIZE })
      .then((d) => { if (active) { setItems(d.items); setTotal(d.total); setError(null) } })
      .catch((err) => { if (active) setError(extractError(err, "Failed to load recent completions")) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page])

  return (
    <div className="space-y-6">
      <div>
        <Link href="/admin/analytics" className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to analytics
        </Link>
        <h1 className="text-2xl font-bold text-on-surface mt-3">Recent Completions</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Every lesson-completion event across all learners, newest first.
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
          No lesson completions recorded yet.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[#3a4a40]/20">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-[#18221d] text-on-surface-variant text-xs uppercase tracking-wider">
                <th className="text-left font-medium px-4 py-3">Learner</th>
                <th className="text-left font-medium px-4 py-3">Lesson</th>
                <th className="text-right font-medium px-4 py-3">Completed</th>
              </tr>
            </thead>
            <tbody>
              {items.map((row, idx) => (
                <tr key={`${row.user_id}-${row.lesson_id}-${idx}`} className="border-t border-[#3a4a40]/10 hover:bg-[#18221d]/60">
                  <td className="px-4 py-3">
                    <Link href={`/admin/users/${row.user_id}`} className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                        <UserIcon className="w-4 h-4 text-primary" />
                      </div>
                      <div className="min-w-0">
                        <div className="font-medium text-on-surface truncate">{row.full_name}</div>
                        <div className="text-xs text-on-surface-variant truncate">{row.email}</div>
                      </div>
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5 text-on-surface-variant">
                      <BookOpenCheck className="w-3.5 h-3.5 text-primary shrink-0" />
                      <span className="truncate">{row.lesson_title}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-right text-on-surface-variant" title={parseUtc(row.completed_at).toLocaleString()}>
                    {timeAgo(row.completed_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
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
