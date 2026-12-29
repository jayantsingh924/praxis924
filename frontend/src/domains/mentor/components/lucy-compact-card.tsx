/*
 * Praxis924 — Lucy's compact mentor card (Lucy Everywhere S4, ADR 0023).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The thread that follows the learner between major screens: track, today's plan effort,
 * and how much has already moved — all straight from the presence payload (Article I:
 * Lucy presents; the planner decided). Warming-up learners get the honest line, never a
 * fake count. NOT used on the lesson viewer or the challenge workspace — those carry
 * richer Lucy surfaces (S2) and a second card would be noise, not presence (Article V).
 */
"use client"

import Link from "next/link"
import { ArrowRight } from "lucide-react"

import { LucyFace } from "./lucy-face"
import { useMentorPresence } from "../hooks/use-mentor-presence"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { LUCY_COMPACT, prettyTrack } from "../lib/lucy-voice"

/**
 * S4-4 — the live badge on Lucy's navigation anchor: today's remaining plan items.
 * Hidden while warming up or at zero (an empty badge is noise, not presence).
 */
export function LucyNavBadge() {
  const presence = useMentorPresence("dashboard")
  if (!presence || presence.warming_up) return null
  const remaining = presence.today_focus.filter((i) => !i.progressed).length
  if (remaining === 0) return null
  return (
    <span
      className="ml-auto shrink-0 min-w-[1.25rem] h-5 px-1.5 rounded-full bg-primary/20 text-primary text-[11px] font-bold inline-flex items-center justify-center tabular-nums"
      data-testid="lucy-nav-badge"
    >
      {remaining}
    </span>
  )
}

export function LucyCompactCard({
  surface,
  className = "",
}: {
  surface: "learn" | "practice" | "progress"
  className?: string
}) {
  const presence = useMentorPresence(surface)
  const user = useAuthStore((s) => s.user)
  if (!presence) return null

  const track = user?.learning_track || ""
  const working = track ? LUCY_COMPACT.working(prettyTrack(track)) : LUCY_COMPACT.workingGeneric
  const moved = presence.today_focus.filter((i) => i.progressed).length

  return (
    <div
      className={`flex items-center gap-3 rounded-xl border border-primary/15 bg-[#18221d] px-3.5 py-2.5 ${className}`}
      data-testid="lucy-compact-card"
    >
      {/* Her face, not a sparkle glyph — one representation everywhere she is named
          (Move 1). This is her avatar, so it takes the `lg` role. */}
      <div className="shrink-0 w-8 h-8 rounded-full flex items-center justify-center overflow-hidden bg-primary/15 border border-primary/30">
        <LucyFace size={26} />
      </div>
      <div className="min-w-0 flex-1 text-sm">
        <p className="text-on-surface truncate">
          <span className="font-bold">Lucy</span>
          <span className="text-on-surface-variant"> — {presence.greeting_seed}</span>
        </p>
        <p className="text-xs text-on-surface-variant truncate">
          {/* An empty skill plan with a live mission (presence re-pointed to the mission
              spine, LJX A4) is NOT "0 focus items": the minutes belong to the mission, so
              counting zero items next to them reads as a contradiction. Say the mission. */}
          {presence.warming_up
            ? LUCY_COMPACT.warmingUp
            : presence.today_focus.length === 0
              ? `${working} ${presence.encouragement || LUCY_COMPACT.warmingUp}`
              : `${working} ${LUCY_COMPACT.items(presence.today_focus.length, presence.est_minutes)}${
                  moved > 0 ? ` ${LUCY_COMPACT.moved(moved)}` : ""
                }`}
        </p>
      </div>
      <Link
        href="/dashboard"
        className="shrink-0 inline-flex items-center gap-1 text-xs font-bold text-primary hover:underline"
      >
        <span className="hidden sm:inline">{LUCY_COMPACT.cta}</span>
        <ArrowRight className="w-3.5 h-3.5" />
      </Link>
    </div>
  )
}
