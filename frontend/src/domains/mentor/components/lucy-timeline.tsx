/*
 * Praxis924 — the mentor timeline: Lucy's visible memory (Lucy Everywhere S4, ADR 0023).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Renders `GET /mentor/timeline` — recorded facts only, server-seeded copy, grouped by
 * time here (grouping is presentation; the API is the pure record). An empty history
 * renders NOTHING (Article V — a fresh learner gets no fabricated past, and no guilt
 * about the absence of one). Silent-absent on fetch failure.
 */
"use client"

import { useEffect, useState } from "react"
import { CheckCircle2, Trophy, Code2, Gauge, History } from "lucide-react"

import { mentorService, MentorTimeline, TimelineEntry } from "../api/mentor-service"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { LUCY_TIMELINE } from "../lib/lucy-voice"

const KIND_ICON = {
  lesson_completed: CheckCircle2,
  mastery_milestone: Trophy,
  challenge_solved: Code2,
  readiness_updated: Gauge,
} as const

export function useMentorTimeline(): MentorTimeline | null {
  const token = useAuthStore((s) => s.token)
  const [timeline, setTimeline] = useState<MentorTimeline | null>(null)
  useEffect(() => {
    if (!token) return
    let alive = true
    mentorService
      .timeline()
      .then((t) => { if (alive) setTimeline(t) })
      .catch(() => { /* silent-absent */ })
    return () => { alive = false }
  }, [token])
  return timeline
}

function groupLabel(iso: string, now: Date): string {
  const at = new Date(iso)
  const day = (d: Date) => Math.floor(d.getTime() / 86_400_000)
  const diff = day(now) - day(at)
  if (diff <= 0) return LUCY_TIMELINE.groups.today
  if (diff === 1) return LUCY_TIMELINE.groups.yesterday
  if (diff < 7) return LUCY_TIMELINE.groups.week
  return LUCY_TIMELINE.groups.earlier
}

function Entries({ entries }: { entries: TimelineEntry[] }) {
  const now = new Date()
  // Audit S5 (owner ruling 2026-08-04): history is LABELED, never filtered. An entry
  // from a different track than the learner's active one carries its technology name,
  // so "Solved Hello JSX" on a .NET dashboard reads as the history it is — Lucy's
  // memory stays complete (Article V cuts both ways: no fabricated past, no erased one).
  const activeTrack = useAuthStore((s) => (s.user?.learning_track || "").toLowerCase())
  let lastGroup = ""
  return (
    <ol className="space-y-1.5">
      {entries.map((e, i) => {
        const Icon = KIND_ICON[e.kind] ?? History
        const group = groupLabel(e.occurred_at, now)
        const header = group !== lastGroup ? group : null
        lastGroup = group
        const otherTrack =
          e.technology_slug && activeTrack && e.technology_slug.toLowerCase() !== activeTrack
            ? e.technology_name || e.technology_slug
            : null
        return (
          <li key={`${e.kind}-${e.occurred_at}-${i}`}>
            {header && (
              <p className="text-[11px] uppercase tracking-wider font-bold text-on-surface-variant/70 mt-3 first:mt-0 mb-1">
                {header}
              </p>
            )}
            <div className="flex items-start gap-2.5 text-sm">
              <Icon className="w-4 h-4 text-primary shrink-0 mt-0.5" />
              <span className="text-on-surface min-w-0">
                {e.title_seed}
                {otherTrack && (
                  <span className="ml-1.5 align-middle text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-[#233029] text-on-surface-variant whitespace-nowrap">
                    {otherTrack}
                  </span>
                )}
              </span>
            </div>
          </li>
        )
      })}
    </ol>
  )
}

/** Full timeline (progress page) or a recent slice (dashboard). Empty ⇒ renders nothing. */
export function LucyTimeline({ recent = 0 }: { recent?: number }) {
  const timeline = useMentorTimeline()
  if (!timeline || timeline.entries.length === 0) return null
  const entries = recent > 0 ? timeline.entries.slice(0, recent) : timeline.entries
  return (
    <section
      className="rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-4 sm:p-5"
      data-testid="lucy-timeline"
    >
      <div className="flex items-center gap-2 mb-3">
        <History className="w-4 h-4 text-primary" />
        <h3 className="text-sm font-bold text-on-surface">
          {recent > 0 ? LUCY_TIMELINE.recentHeading : LUCY_TIMELINE.heading}
        </h3>
      </div>
      <Entries entries={entries} />
    </section>
  )
}
