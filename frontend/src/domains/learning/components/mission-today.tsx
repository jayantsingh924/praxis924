// Praxis924 — Today's Mission renderer (LJX Phase A, slice A2). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
"use client"

/**
 * Mode 1 of the Learning Journey — the expanded render of `GET /mentor/mission`.
 * ONE planner, many renderers: item 1 IS the Journey Authority's act, so this list,
 * the dashboard's Journey card, and Lucy can never disagree (owner spine 2026-08-05).
 *
 * Rules this component is bound by:
 * - Golden rule: outcome language only — never implementation ("3 MCQs") counts.
 * - Budget renders as a LABEL (Light/Normal/Focused/Deep), never minutes (owner Q3).
 * - Progress is evidence-framed (`evidence_goals`), never a checkbox count.
 * - Skip is a signal, never an error or a guilt moment (D3/P1).
 * - Six states, each with a truth rule (brief §5): loading skeleton · honest
 *   warming-up · active · partial (done items stay visible — evidence, not deleted) ·
 *   complete (promise-safe closure) · error with retry (this page's question needs an
 *   answer, so unlike the dashboard line it never goes silent-absent).
 * - `unlocks` renders ONLY when the curriculum metadata exists — never fabricated.
 */
import { useCallback, useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowRight, BookOpen, Brain, Swords, Repeat, CheckCircle2, RefreshCw, X } from "lucide-react"
import { mentorService, Mission, MissionItem } from "@/domains/mentor/api/mentor-service"
import { JOURNEY_ACTS, MISSION, continueBecause } from "@/domains/mentor/lib/lucy-voice"
import { mark, JourneyAct } from "../api/journey-service"

function itemIcon(item: MissionItem) {
  if (item.kind === "continue") return BookOpen
  if (item.kind === "review") return Repeat
  return item.challenge_id ? Swords : Brain
}

/** One vocabulary: item 1 phrases its because through the SAME map the Journey card
 *  uses; reviews use the shared review line; recommendations carry the engine's own
 *  observation seed verbatim (it is already a full sentence about this learner). */
function becauseLine(item: MissionItem): string {
  if (item.kind === "continue") return continueBecause(item.because, [])
  if (item.kind === "review") return MISSION.reviewBecause
  return item.because ? `Because ${item.because}.` : ""
}

function ctaFor(item: MissionItem): string {
  if (item.kind === "continue") return JOURNEY_ACTS[item.act as keyof typeof JOURNEY_ACTS]?.cta ?? "Continue"
  if (item.kind === "review") return "Start the review"
  return item.challenge_id ? "Practice in code" : "Open the lesson"
}

/** A3 — the dashboard's compact render (owner Q1): ONE quiet line under the Journey
 *  card, never a second card competing with it. Opens the Learning Journey, where the
 *  same mission renders expanded. Truth rules: silent-absent on error AND while
 *  warming up (the dashboard already owns its zero-state line — a second absence
 *  claim would duplicate it); the item count is outcome-level, minutes never render
 *  (owner Q3 — the label carries the size). */
export function MissionLine() {
  const [mission, setMission] = useState<Mission | null>(null)

  useEffect(() => {
    let cancelled = false
    mentorService.mission()
      .then((m) => { if (!cancelled) setMission(m) })
      .catch(() => { /* silent-absent — the Journey card still answers "what now" */ })
    return () => { cancelled = true }
  }, [])

  if (!mission || mission.warming_up || mission.items.length === 0) return null

  const { done, total } = mission.evidence_goals
  const settled = mission.items.every((i) => i.state !== "pending")
  const budgetLabel = MISSION.budget[mission.budget_label] ?? ""
  const summary = settled
    ? MISSION.complete
    : [
        `${mission.items.length} item${mission.items.length === 1 ? "" : "s"}`,
        budgetLabel.toLowerCase(),
        done > 0 ? MISSION.evidence(done, total) : "",
      ].filter(Boolean).join(" · ")

  return (
    <Link
      href="/journey"
      className="group flex items-center gap-2 px-1 text-sm text-on-surface-variant hover:text-on-surface transition-colors"
      data-testid="mission-line"
    >
      <span className="text-xs font-bold text-primary tracking-wider uppercase shrink-0">{MISSION.heading}</span>
      <span className="truncate">{summary}</span>
      <ArrowRight className="w-3.5 h-3.5 shrink-0 opacity-60 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all" />
    </Link>
  )
}

export function MissionToday() {
  const router = useRouter()
  const [mission, setMission] = useState<Mission | null>(null)
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)
  const [skipping, setSkipping] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setFailed(false)
    try {
      setMission(await mentorService.mission())
    } catch {
      setFailed(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const skip = async (item: MissionItem) => {
    setSkipping(item.id)
    try {
      await mentorService.skipMissionItem(item.id)
      // Re-read rather than patch: the mission is derived on read, and the server is
      // the only authority on states (a local flip could disagree with a mid-day
      // recomposition). Same-day determinism makes this cheap.
      setMission(await mentorService.mission())
    } catch {
      /* skip is best-effort — the item simply stays pending */
    } finally {
      setSkipping(null)
    }
  }

  const go = (item: MissionItem) => {
    if (item.kind === "recommendation" && item.challenge_id && item.challenge_lesson_id) {
      router.push(`/practice/${item.challenge_lesson_id}?challenge=${item.challenge_id}`)
    } else if (item.lesson_id) {
      router.push(`/learn/lessons/${item.lesson_id}`)
    }
  }

  // ── Loading: skeleton, never placeholder copy ─────────────────────────────────
  if (loading && !mission) {
    return (
      <section aria-label={MISSION.heading} className="p-6 rounded-2xl border border-[#3a4a40]/10 bg-[#18221d]/40 animate-pulse">
        <div className="h-4 w-36 bg-surface-container-highest rounded mb-4" />
        <div className="space-y-3">
          <div className="h-14 bg-surface-container-highest/60 rounded-xl" />
          <div className="h-14 bg-surface-container-highest/40 rounded-xl" />
        </div>
      </section>
    )
  }

  // ── Error: this page's one question needs an answer — retry, never silence ────
  if (failed) {
    return (
      <section aria-label={MISSION.heading} className="p-6 rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/40 flex items-center justify-between gap-3 flex-wrap">
        <p className="text-sm text-on-surface-variant">{MISSION.error}</p>
        <button onClick={load} className="inline-flex items-center gap-2 border border-primary/40 text-primary px-3 py-1.5 rounded-lg text-sm font-bold hover:bg-primary/10 active:scale-95 transition-all">
          <RefreshCw className="w-4 h-4" /> {MISSION.retry}
        </button>
      </section>
    )
  }

  if (!mission) return null

  // ── Warming up: honest, never an invented task (D3) ───────────────────────────
  if (mission.warming_up || mission.items.length === 0) {
    return (
      <section aria-label={MISSION.heading} className="p-6 rounded-2xl border border-[#3a4a40]/10 bg-[#18221d]/40">
        <h3 className="text-xs font-bold text-primary tracking-wider uppercase mb-2">{MISSION.heading}</h3>
        <p className="text-sm text-on-surface-variant">{MISSION.warmingUp}</p>
      </section>
    )
  }

  const { done, total } = mission.evidence_goals
  const settled = mission.items.every((i) => i.state !== "pending")
  const budgetLabel = MISSION.budget[mission.budget_label] ?? ""

  return (
    <section aria-label={MISSION.heading} className="p-6 rounded-2xl border border-primary/20 bg-[#18221d]/60 relative overflow-hidden animate-fade">
      <div className="absolute -left-10 -top-10 w-32 h-32 bg-primary/10 rounded-full blur-3xl" />
      <div className="relative z-10">
        {/* Header: heading · budget label · evidence-framed progress */}
        <div className="flex items-center justify-between gap-3 flex-wrap mb-1">
          <h3 className="text-xs font-bold text-primary tracking-wider uppercase">{MISSION.heading}</h3>
          {budgetLabel && <span className="text-xs text-on-surface-variant">{budgetLabel}</span>}
        </div>
        {total > 0 && (
          <div className="mb-4">
            <p className="text-xs text-on-surface-variant mb-1.5">{MISSION.evidence(done, total)}</p>
            <div className="w-full max-w-xs h-1.5 bg-surface-container-highest rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-[#10e0a0] to-[#5eead4] rounded-full transition-all duration-500"
                style={{ width: `${total ? Math.round((100 * done) / total) : 0}%` }}
              />
            </div>
          </div>
        )}

        {/* Complete: the D8 reflection (A5) — closure + only composer-bound facts */}
        {settled && (
          <div className="mb-4">
            <p className="text-sm text-on-surface flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-primary shrink-0" /> {MISSION.complete}
            </p>
            {mission.reflection && MISSION.reflectionTomorrow(mission.reflection.reviews_due_tomorrow) && (
              <p className="text-xs text-on-surface-variant mt-1.5 pl-6">
                {MISSION.reflectionTomorrow(mission.reflection.reviews_due_tomorrow)}
              </p>
            )}
          </div>
        )}

        <ol className="space-y-3">
          {mission.items.map((item, idx) => {
            const Icon = itemIcon(item)
            const because = becauseLine(item)
            const isPrimary = idx === 0 && item.state === "pending"
            const inactive = item.state !== "pending"
            return (
              <li
                key={item.id}
                // Stacked on phones, row on sm+: with a long CTA ("Take the Quick
                // Check") plus the skip button, a single 375px row squeezes the
                // min-w-0 title block to zero width — the browser pass caught the
                // title rendering as hidden (the dense-row bug class from CLAUDE.md).
                className={`p-4 rounded-xl border flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 bg-[#18221d] transition-all ${
                  isPrimary ? "border-primary/50 bg-primary/5" : "border-[#3a4a40]/20"
                } ${inactive ? "opacity-60" : ""}`}
              >
                <div className="flex items-start gap-3 min-w-0">
                  <div className={`w-9 h-9 rounded-full flex items-center justify-center shrink-0 mt-0.5 ${
                    item.state === "done" ? "bg-primary/20 text-primary"
                      : isPrimary ? "bg-primary text-[#04261b]"
                      : "bg-surface-container-highest text-on-surface-variant"
                  }`}>
                    {item.state === "done" ? <CheckCircle2 className="w-4 h-4" /> : <Icon className="w-4 h-4" />}
                  </div>
                  <div className="min-w-0">
                    <p className={`font-medium truncate ${inactive ? "text-on-surface-variant" : "text-on-surface"}`}>
                      {item.title}
                    </p>
                    {/* One quiet line: the why. Done/skipped items keep their row —
                        evidence stays visible, never deleted — but drop the pitch. */}
                    {item.state === "pending" && because && (
                      <p className="text-xs text-on-surface-variant mt-0.5 line-clamp-2">{because}</p>
                    )}
                    {item.state === "done" && (
                      <p className="text-xs text-primary/80 mt-0.5">{MISSION.doneLabel}</p>
                    )}
                    {item.state === "skipped" && (
                      <p className="text-xs text-on-surface-variant mt-0.5">{MISSION.skippedLabel}</p>
                    )}
                    {/* Unlocks: renders ONLY when the metadata exists (LJX-R4) */}
                    {item.unlocks && item.state === "pending" && (
                      <p className="text-xs text-on-surface-variant/80 mt-0.5">Unlocks {item.unlocks}</p>
                    )}
                  </div>
                </div>
                {item.state === "pending" && (
                  <div className="flex items-center gap-1.5 shrink-0 self-end sm:self-auto">
                    <button
                      onClick={() => go(item)}
                      {...(item.kind === "continue" ? mark(true, item.act as JourneyAct) : {})}
                      className={`px-3 sm:px-4 py-2 rounded-lg text-sm transition-all active:scale-95 ${
                        isPrimary
                          ? "bg-primary text-[#04261b] font-bold shadow-[0_4px_12px_rgba(16,224,160,0.3)]"
                          : "border border-[#3a4a40]/40 text-on-surface-variant hover:bg-[#233029]"
                      }`}
                    >
                      {ctaFor(item)}
                    </button>
                    {item.skippable && (
                      <button
                        onClick={() => skip(item)}
                        disabled={skipping === item.id}
                        aria-label={`${MISSION.skip}: ${item.title}`}
                        title={MISSION.skip}
                        className="p-2 rounded-lg text-on-surface-variant/60 hover:text-on-surface-variant hover:bg-[#233029] transition-colors disabled:opacity-40"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                )}
              </li>
            )
          })}
        </ol>
      </div>
    </section>
  )
}
