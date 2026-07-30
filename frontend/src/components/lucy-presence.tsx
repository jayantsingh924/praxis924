/*
 * Praxis924 — Lucy's presence card: her home inside the application (ADR 0020).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * ONE component, driven by Mentor OS's `lead` facet — the learner should recognise
 * Lucy instantly on every surface and feel an ongoing relationship, never a widget
 * that resets. It only RENDERS Mentor OS output (today's plan + the longitudinal
 * "we've been here before" thread); it computes no intelligence and mutates nothing
 * (L1/L8 — Lucy is the voice, Mentor OS is the brain).
 *
 * Dormant today: with no skill-tagged content there is no plan, so Lucy is honestly
 * `warming_up` (D8) rather than faking guidance.
 */
"use client"

import { useRouter } from "next/navigation"
import { Sparkles, ArrowRight, Target, RotateCw, Compass, ChevronRight, BookOpen } from "lucide-react"

import { LucyMark } from "./lucy-mark"
import { useMentorPresence } from "../services/use-mentor-presence"
import { useAuthStore } from "../store/use-auth-store"
import { LUCY_STARTING_FRAME, lucyDailyGreeting, prettyTrack } from "../lib/lucy-voice"

// The planner's three buckets (planner_service._build_items) → a glanceable icon.
const KIND_ICON: Record<string, typeof Target> = {
  review_due: RotateCw,
  weak_unlocked: Target,
  frontier: Compass,
}

// D-5 spirit, no new selection logic: the planner's item `kind` decides which of the
// item's EXISTING attachments is the primary action — practice kinds lead with the
// challenge (when one is attached), learning kinds lead with the lesson.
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

export function LucyPresence({
  surface = "dashboard",
  hero = false,
  className = "",
}: {
  surface?: "dashboard" | "learn" | "progress"
  /** S3-1: the dashboard-hero variant — time-of-day greeting, Lucy leads the page. */
  hero?: boolean
  className?: string
}) {
  const router = useRouter()
  const presence = useMentorPresence(surface)
  const user = useAuthStore((s) => s.user)

  // Guests, pre-hydration, or before Lucy has loaded: render nothing. No skeleton
  // (an ambient presence shouldn't flash a loader) and no SSR/first-paint mismatch.
  // (Client-only data ⇒ the greeting below never SSRs, so reading the clock is safe.)
  if (!presence) return null

  const celebrating = presence.lead === "celebration"
  const firstName = (user?.full_name || "").split(" ")[0] || undefined
  const greeting =
    hero && !presence.warming_up
      ? lucyDailyGreeting(new Date().getHours(), firstName)
      : presence.greeting_seed

  return (
    <section
      className={`relative overflow-hidden rounded-2xl border p-5 sm:p-6 animate-rise ${
        celebrating
          ? "border-amber-400/30 bg-gradient-to-br from-[#1c2320] to-[#2a2410]"
          : "border-primary/20 bg-gradient-to-br from-[#18221d] to-[#132a22]"
      } ${className}`}
    >
      <div
        className={`absolute -right-8 -top-8 w-40 h-40 rounded-full blur-3xl pointer-events-none ${
          celebrating ? "bg-amber-400/10" : "bg-primary/10"
        }`}
      />
      <div className="relative z-10 flex items-start gap-4">
        {/* Lucy's mark — identical on every surface, so she's instantly recognisable. */}
        <div
          className={`shrink-0 w-11 h-11 rounded-full flex items-center justify-center border ${
            celebrating ? "bg-amber-400/15 border-amber-400/30" : "bg-primary/15 border-primary/30"
          }`}
        >
          <LucyMark size={30} />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-bold text-on-surface">Lucy</span>
            {/* Voice guide rule 3: her name is the label. A permanent "your learning
                mentor" badge was a role announcement in chrome form. While she is
                warming up, "getting to know you" stays — that is a fact, not a role. */}
            {presence.warming_up && (
              <span className="text-xs text-on-surface-variant">getting to know you</span>
            )}
          </div>

          <p className={`text-on-surface mt-1 ${hero ? "text-base sm:text-lg font-semibold" : "text-sm"}`}>
            {greeting}
          </p>

          {/* Today's focus — a read-only rendering of the daily plan. The primary link
              follows the planner's item kind (challenge-first for practice kinds). */}
          {presence.today_focus.length > 0 && (
            <ul className="mt-3 space-y-1.5">
              {presence.today_focus.map((it) => {
                const Icon = KIND_ICON[it.kind] || Target
                const path = primaryPath(it)
                return (
                  <li key={it.skill_id} data-testid="lucy-plan-item">
                    <button
                      type="button"
                      disabled={!path}
                      onClick={() => path && router.push(path)}
                      title={path ? `Open ${it.lesson_title || it.challenge_title}` : undefined}
                      className={`w-full flex items-start gap-2.5 text-sm text-left rounded-lg -mx-1.5 px-1.5 py-1 transition-colors ${
                        path ? "hover:bg-[#233029]/60 cursor-pointer" : "cursor-default"
                      }`}
                    >
                      <Icon className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                      <span className="min-w-0 flex-1">
                        {it.skill_name && (
                          <span className="font-semibold text-on-surface">{it.skill_name}</span>
                        )}
                        {it.skill_name && <span className="text-on-surface-variant"> — </span>}
                        <span className="text-on-surface-variant">{it.reason}</span>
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
          )}

          {!presence.warming_up && presence.encouragement && (
            <p className="text-xs text-on-surface-variant mt-3">{presence.encouragement}</p>
          )}

          {/* S1-4 (ADR 0023, prime directive): the zero-evidence starting frame. Lucy
              knows the CURRICULUM (catalogue data) — she does not know the LEARNER yet,
              and the copy separates those knowledge kinds explicitly. Navigation voiced
              by Lucy; never a mastery claim. */}
          {presence.warming_up && <StartingFrame onNavigate={(p) => router.push(p)} />}

          {/* The ongoing thread — Lucy narrating the longitudinal record ("yesterday
              we planned…", "you hit a milestone"). This is what makes her feel present. */}
          {presence.continuity.length > 0 && (
            <div className="mt-3 pt-3 border-t border-[#3a4a40]/25 space-y-1">
              {presence.continuity.map((c, i) => (
                <p key={i} className="text-xs text-on-surface-variant/80">
                  {c.text_seed}
                </p>
              ))}
            </div>
          )}

          {/* One quiet way in — talk to Lucy. Read-only; never a mutating action. */}
          {/* (kept below the starting frame so "start learning" stays the primary path) */}
          <button
            onClick={() => router.push("/chat")}
            className="mt-4 inline-flex items-center gap-1.5 text-xs font-bold text-primary hover:underline"
          >
            {presence.warming_up ? "Talk to Lucy" : "Continue with Lucy"}
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </section>
  )
}

function StartingFrame({ onNavigate }: { onNavigate: (path: string) => void }) {
  const user = useAuthStore((s) => s.user)
  const track = user?.learning_track || ""
  const label = track ? prettyTrack(track) : ""
  return (
    <div className="mt-3 rounded-xl bg-[#101b16]/70 border border-primary/10 p-3 space-y-2">
      <p className="text-sm text-on-surface">
        {track ? LUCY_STARTING_FRAME.known(label) : "I know this curriculum inside out. What I don't know yet is you."}
      </p>
      <p className="text-xs text-on-surface-variant">{LUCY_STARTING_FRAME.promise}</p>
      <button
        type="button"
        onClick={() => onNavigate(track ? `/learn/${track}` : "/learn")}
        className="inline-flex items-center gap-1.5 text-sm font-bold bg-primary-container text-on-primary-container px-4 py-2 rounded-lg hover:bg-primary transition-all active:scale-[0.99]"
      >
        <BookOpen className="w-4 h-4" />
        {track ? LUCY_STARTING_FRAME.cta(label) : LUCY_STARTING_FRAME.ctaGeneric}
      </button>
    </div>
  )
}
