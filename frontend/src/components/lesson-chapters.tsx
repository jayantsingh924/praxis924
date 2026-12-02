/*
 * Praxis924 — lesson viewer chapter nav (all lessons in a framework, grouped by level).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Check, Loader2, BookText } from "lucide-react"
import { progressService, stateAtLeast } from "../services/progress-service"
import type { LessonStateName } from "../services/progress-service"
import type { ContentSummary, LessonLevel } from "../services/admin-service"

const LEVEL_ORDER: Record<string, number> = { basic: 0, intermediate: 1, advanced: 2 }
const LEVEL_LABELS: Record<string, string> = {
  basic: "Basic",
  intermediate: "Intermediate",
  advanced: "Advanced",
}

/** Basics→advanced, then by order_index — the canonical lesson sequence for a framework.
 * Shared with the lesson viewer so Previous/Next chapter nav matches this chapters rail. */
export function sortChapters(items: ContentSummary[]): ContentSummary[] {
  return [...items].sort(
    (a, b) => (LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level]) || (a.order_index - b.order_index)
  )
}

/**
 * Docs-style table of contents for the lesson viewer: lists every published lesson in the
 * current framework, grouped basics→advanced, with the active lesson highlighted and a ✓ on
 * completed ones. Navigates client-side (Link) so switching lessons stays snappy.
 *
 * `items` is fetched once by the parent page (which also needs the same sorted list for
 * Previous/Next chapter nav) and passed down here, rather than this component fetching its
 * own copy — avoids firing the same `listLessons` request twice per page load.
 */
export function LessonChapters({
  items,
  loading,
  currentId,
  frameworkId,
  onNavigate,
}: {
  items: ContentSummary[]
  loading: boolean
  currentId: string
  /** Enables the canonical bulk state fetch (one call per framework — never N GETs). */
  frameworkId?: string
  /** Called when a lesson link is clicked — used to close the mobile drawer. */
  onNavigate?: () => void
}) {
  // Completion State Machine (Amendment 2): the rail reads the canonical bulk
  // states — the legacy completedLessonIds fetch is DELETED. ✓ = quiz gate earned.
  const [states, setStates] = useState<Record<string, LessonStateName>>({})

  useEffect(() => {
    // Drop the previous framework's states before (or instead of) fetching: keeping
    // them meant the header count kept reporting the framework the learner just left
    // until the new read landed. (Review, 2026-08-01.)
    setStates({})
    if (!frameworkId) return
    let live = true
    progressService.frameworkLessonStates(frameworkId)
      .then((rows) => {
        if (live) setStates(Object.fromEntries(rows.map((r) => [r.lesson_id, r.state])))
      })
      .catch(() => { /* rail renders without checkmarks; lessons still navigate */ })
    return () => { live = false }
  }, [frameworkId])
  const completed = new Set(
    Object.entries(states).filter(([, s]) => stateAtLeast(s, "quiz_done")).map(([id]) => id),
  )

  // Group while preserving the basics→advanced sort order.
  const groups: { level: LessonLevel; lessons: ContentSummary[] }[] = []
  for (const c of items) {
    let g = groups.find((x) => x.level === c.level)
    if (!g) {
      g = { level: c.level, lessons: [] }
      groups.push(g)
    }
    g.lessons.push(c)
  }

  return (
    <nav className="space-y-5">
      <div className="flex items-center justify-between gap-2 px-2">
        <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-widest text-on-surface-variant/70">
          <BookText className="w-3.5 h-3.5" /> Chapters
        </div>
        {!loading && items.length > 0 && (
          <span className="text-[10px] font-mono text-on-surface-variant/60 tabular-nums">
            {completed.size}/{items.length}
          </span>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-8">
          <Loader2 className="w-4 h-4 animate-spin text-primary" />
        </div>
      ) : groups.length === 0 ? (
        <p className="px-2 text-xs text-on-surface-variant">No other lessons here yet.</p>
      ) : (
        groups.map((g) => (
          <div key={g.level} className="space-y-1">
            <p className="px-2 text-[10px] font-bold uppercase tracking-wider text-on-surface-variant/50">
              {LEVEL_LABELS[g.level] || g.level}
            </p>
            <ul className="space-y-0.5">
              {g.lessons.map((c) => {
                const active = c.id === currentId
                const done = completed.has(c.id)
                return (
                  <li key={c.id}>
                    <Link
                      href={`/learn/lessons/${c.id}`}
                      onClick={onNavigate}
                      title={c.title}
                      aria-current={active ? "page" : undefined}
                      className={`group flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm transition-colors border-l-2 ${
                        active
                          ? "border-primary bg-primary/10 text-primary font-semibold"
                          : "border-transparent text-on-surface-variant hover:text-on-surface hover:bg-[#233029]"
                      }`}
                    >
                      <span
                        className={`shrink-0 w-4 h-4 rounded-full grid place-items-center text-[9px] font-bold ${
                          done
                            ? "bg-emerald-500/20 text-emerald-300"
                            : active
                              ? "bg-primary/20 text-primary"
                              : "bg-[#233029] text-on-surface-variant/60 group-hover:bg-primary/15"
                        }`}
                      >
                        {done ? <Check className="w-3 h-3" /> : ""}
                      </span>
                      <span className="flex-1 truncate leading-tight">{c.title}</span>
                    </Link>
                  </li>
                )
              })}
            </ul>
          </div>
        ))
      )}
    </nav>
  )
}
