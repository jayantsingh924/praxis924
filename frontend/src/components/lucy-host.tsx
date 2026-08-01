/*
 * Praxis924 — Lucy hosting the dashboard, ACTION-FIRST (owner rework, 2026-07-30).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * The first host pass made her line the page's 32px headline with a 280px body —
 * which read as a homepage, not a dashboard. The introduction happened in
 * onboarding; the dashboard's job is "what do I do today", answered in the first
 * second. So the hierarchy is now:
 *
 *     short greeting → TODAY'S PLAN (the action) → Lucy, present beside it
 *
 * She never re-introduces herself and never repeats onboarding's philosophy copy —
 * a mentor who met you yesterday doesn't restate her mission every morning. The
 * warming-up line is the philosophy in five words, pointed at an action:
 * "Let's gather some evidence."
 *
 * Every plan item carries its WHY (the planner's `reason`) — Mentor OS's
 * explainability principle in the UI: no recommendation without its because.
 *
 * Constitutionally unchanged: mentor state via the presence map (§0), evidence
 * before celebration, nothing claimed that isn't known.
 */
"use client"

import { useRouter } from "next/navigation"
import { ArrowRight, Target, RotateCw, Compass, ChevronRight } from "lucide-react"

import { useMentorPresence } from "../services/use-mentor-presence"
import { useAuthStore } from "../store/use-auth-store"
import { LUCY_STARTING_FRAME, LUCY_HOST, lucyDailyGreeting, prettyTrack } from "../lib/lucy-voice"
import { expressionFor } from "../lib/lucy-presence-map"
import { LucyExpression } from "./lucy-expression"

// The planner's buckets (planner_service._build_items) → a glanceable icon.
const KIND_ICON: Record<string, typeof Target> = {
  review_due: RotateCw,
  weak_unlocked: Target,
  frontier: Compass,
}

// D-5 spirit, no new selection logic: practice kinds lead with the challenge when
// one is attached; learning kinds lead with the lesson.
const CHALLENGE_FIRST = new Set(["practice", "varied_practice"])

function primaryPath(it: {
  kind: string
  lesson_id: string
  challenge_id: string
  challenge_lesson_id: string
}): string {
  if (CHALLENGE_FIRST.has(it.kind) && it.challenge_id && it.challenge_lesson_id)
    return `/practice/${it.challenge_lesson_id}?challenge=${it.challenge_id}`
  if (it.lesson_id) return `/learn/lessons/${it.lesson_id}`
  if (it.challenge_id && it.challenge_lesson_id)
    return `/practice/${it.challenge_lesson_id}?challenge=${it.challenge_id}`
  return ""
}

export function LucyHost() {
  const router = useRouter()
  const presence = useMentorPresence("dashboard")
  const user = useAuthStore((s) => s.user)

  // An ambient presence never flashes a loader (A7).
  if (!presence) return null

  const firstName = (user?.full_name || "").split(" ")[0] || undefined
  const track = user?.learning_track || ""
  const focus = presence.today_focus

  // The MENTOR STATE this surface is in — never an expression (presence map §0).
  const state = presence.warming_up
    ? "greeting"
    : presence.lead === "celebration"
      ? "milestone"
      : "daily_plan"
  const expression = expressionFor(state)

  return (
    <section className="pt-2 sm:pt-4">
      {/* Motion experiment (owner, 2026-07-30): the page composes itself calmly —
          greeting, then the plan, then the quiet footer lines, Lucy fading in
          beside them. One gentle pass on arrival; nothing loops, nothing bounces.
          The stagger is 80ms steps: perceptible as calm order, not as a show. */}
      <div className="flex items-start gap-4 sm:gap-6">
        <div className="min-w-0 flex-1">
          {/* Short greeting — ~40% smaller than the old 32px headline. The page's
              visual weight belongs to the plan, not to the salutation. */}
          <h1 className="font-headline-lg text-xl sm:text-2xl font-bold text-on-surface motion-settle">
            {lucyDailyGreeting(new Date().getHours(), firstName)}
          </h1>

          {presence.warming_up ? (
            <>
              <p className="mt-2 text-[15px] text-on-surface-variant motion-settle" style={{ animationDelay: "80ms" }}>
                {LUCY_HOST.warmingLine}
              </p>
              <button
                onClick={() => router.push(track ? `/learn/${track}` : "/learn")}
                className="mt-4 inline-flex items-center gap-2 text-[15px] font-bold text-primary hover:gap-3 transition-all motion-settle"
                style={{ animationDelay: "80ms" }}
              >
                {track ? LUCY_STARTING_FRAME.cta(prettyTrack(track)) : LUCY_STARTING_FRAME.ctaGeneric}
                <ArrowRight className="w-4 h-4" />
              </button>
            </>
          ) : (
            focus.length > 0 && (
              <div className="mt-3 motion-settle" style={{ animationDelay: "80ms" }}>
                <p className="text-xs uppercase tracking-wider font-bold text-on-surface-variant/70 mb-1.5">
                  {LUCY_HOST.planHeading}
                </p>
                <ul className="space-y-1">
                  {focus.map((it) => {
                    const Icon = KIND_ICON[it.kind] || Target
                    const path = primaryPath(it)
                    return (
                      <li key={it.skill_id} data-testid="lucy-plan-item">
                        <button
                          type="button"
                          disabled={!path}
                          onClick={() => path && router.push(path)}
                          title={path ? `Open ${it.lesson_title || it.challenge_title}` : undefined}
                          className={`w-full flex items-start gap-2.5 text-sm text-left rounded-lg -mx-1.5 px-1.5 py-1.5 transition-colors ${
                            path ? "hover:bg-[#233029]/60 cursor-pointer" : "cursor-default"
                          }`}
                        >
                          <Icon className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                          <span className="min-w-0 flex-1">
                            <span className="font-semibold text-on-surface">{it.skill_name}</span>
                            {/* The WHY, always — explainability is the differentiator. */}
                            <span className="text-on-surface-variant"> — {it.reason}</span>
                          </span>
                          <span className="shrink-0 text-xs tabular-nums text-on-surface-variant/70 mt-0.5">
                            {it.est_minutes}m
                          </span>
                          {path && (
                            <ChevronRight className="w-4 h-4 text-on-surface-variant/60 shrink-0 mt-0.5" />
                          )}
                        </button>
                      </li>
                    )
                  })}
                </ul>
              </div>
            )
          )}

          {/* The longitudinal thread — quiet, below the fold of attention. */}
          {presence.continuity.length > 0 && (
            <p className="mt-4 text-xs text-on-surface-variant/70 motion-settle" style={{ animationDelay: "160ms" }}>
              {presence.continuity[0].text_seed}
            </p>
          )}

          {/* The dashboard suppresses the floating launcher (she hosts here) and Lucy
              left the sidebar (she is the interface, not a feature) — so this quiet
              link is the page's one way into a conversation with her. */}
          {/* Context handoff (owner: dashboard and chat are one product): opening
              chat from here carries today's lesson, so the conversation starts
              already knowing what the learner is working on. */}
          <button
            onClick={() => {
              const lid = focus[0]?.lesson_id
              router.push(lid ? `/chat?lesson_id=${lid}` : "/chat")
            }}
            className="mt-4 inline-flex items-center gap-1.5 text-xs font-bold text-on-surface-variant hover:text-primary transition-colors motion-settle"
            style={{ animationDelay: "160ms" }}
          >
            {LUCY_HOST.ask}
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Present beside the plan, not towering over it. `motion-soft`: she fades
            in — appears, never performs an entrance (no slide, no scale). */}
        <LucyExpression expression={expression} size="lg" priority className="shrink-0 hidden sm:block motion-soft" />
        <LucyExpression expression={expression} size={104} className="shrink-0 sm:hidden motion-soft" />
      </div>
    </section>
  )
}
