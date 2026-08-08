/*
 * Praxis924 — learner dashboard (Dashboard IA contract D1–D7).
 *
 * Hierarchy (temporal only — structural content lives on Roadmap). Sprint 2 ruling R1
 * put the mentor above the numbers; the owner's beta review (2026-08-07, D-UX-02/04/06)
 * finished the thought and put the mentor FIRST:
 *
 *   "User app kholta hai. Pehla sawal: mujhe aaj kya karna hai? — na ki main kaha ruk
 *    gaya tha. Resume card important hai, lekin emotional anchor nahi hai."
 *
 * That is ADR 0031's invariant applied to pixel order — the Dashboard answers "what
 * deserves my attention today?", and the mentor owns that answer.
 *   1. Lucy + Mentor Notes (voice only — never a destination)
 *   2. Today's Mission     (one quiet line)
 *   3. Continue Learning   (Journey Authority consumer — STILL the sole primary CTA)
 *   4. Today's Progress    (three tiles + one interpretation line; zero state = one line)
 *   5. Recent Activity
 *
 * Moving Lucy up does NOT create a competing CTA: she gains no button, so the contract's
 * real invariant (one primary action) is untouched by the reorder.
 *
 * Dashboard never derives or repairs journey state (D7). It renders the effective
 * act from Resume only.
 *
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import Link from "next/link"
import { useEffect, useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import {
  BookOpen,
  Map,
  CheckCircle2,
  Target,
  Flame,
  Swords,
  AlertTriangle,
  RotateCw,
} from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { progressService } from "../../../services/progress-service"
import { learnerService, LearnerState } from "../../../services/learner-service"
import { mentorService } from "../../../services/mentor-service"
import { continueBecause, JOURNEY_ACTS, LESSON_STATE_LABELS, RESUME, resumeWhere } from "../../../lib/lucy-voice"
import { progressMeaning } from "../../../lib/progress-meaning"
import { isInLesson, mark, DASHBOARD_PRIMARY, dashboardPrimaryHref } from "../../../services/journey-service"
import { extractError } from "../../../services/admin-service"
import { InstallPromptBanner } from "../../../components/install-prompt-banner"
import { LucyHost } from "../../../components/lucy-host"
import { LucyMentorHome } from "../../../components/lucy-mentor-home"
import { MissionLine } from "../../../components/mission-today"
import { LucyTimeline } from "../../../components/lucy-timeline"
import { DASHBOARD_ZERO } from "../../../lib/lucy-voice"

/**
 * Quiet chips only — never primary (contract D3). Roadmap is the structural escape;
 * Mock Interview is a side tool. No curriculum browser here (R5).
 */
const SHORTCUTS = [
  { label: "Your Journey", href: "/journey", icon: Map },
  { label: "Mock Interview", href: "/mock-interview", icon: Swords },
] as const

/* ------------------------------------------------------------------ shared */

function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse bg-[#18221d] border border-[#3a4a40]/20 rounded-xl ${className}`} />
}

function ErrorNotice({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="flex items-center justify-between gap-3 bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3 text-sm text-red-300">
      <div className="flex items-center gap-2 min-w-0">
        <AlertTriangle className="w-4 h-4 shrink-0" />
        <span className="truncate">{message}</span>
      </div>
      <button
        onClick={onRetry}
        className="shrink-0 inline-flex items-center gap-1.5 text-xs font-bold text-red-200 hover:text-white transition-colors"
      >
        <RotateCw className="w-3.5 h-3.5" /> Retry
      </button>
    </div>
  )
}



/* -------------------------------------------------------------------- page */

// The social activity feed is gone (owner IA pass): peer activity reflects other
// people's behaviour, not this learner's model — it earned no dashboard space.
// The Leaderboard and Badges TABS followed it in Sprint 2 (rulings R3 + proposal #11,
// owner 2026-08-05): the dashboard is for learning, not competing, and the badges grid
// already lives on /progress with full context — this page's copy was a duplicate whose
// own "View all" button admitted where it belonged. Three-questions rule: neither tab
// answered "where am I / what next / how am I progressing".

export default function DashboardPage() {
  const router = useRouter()
  const user = useAuthStore((s) => s.user)
  const userId = user?.id

  const [lstate, setLstate] = useState<LearnerState | null>(null)
  const [coreLoading, setCoreLoading] = useState(true)
  const [coreError, setCoreError] = useState<string | null>(null)
  const [coreReload, setCoreReload] = useState(0)

  // `user` is read from localStorage synchronously, so the greeting differs
  // between the server render (guest) and the client's first paint (real user),
  // which React rejects as a hydration mismatch (#418). Gate the name behind a
  // mounted flag so both first renders match, then fill it in after mount.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  useEffect(() => {
    if (!userId) return
    let cancelled = false
    ;(async () => {
      setCoreLoading(true)
      setCoreError(null)
      try {
        const learnerState = await learnerService.getState()
        if (cancelled) return
        setLstate(learnerState)
      } catch (e) {
        if (!cancelled) setCoreError(extractError(e, "Failed to load your progress"))
      } finally {
        if (!cancelled) setCoreLoading(false)
      }
    })()
    return () => { cancelled = true }
    // Keyed on the id, not the `user` object — the layout's getProfile() writes a
    // fresh object into the store on mount, which would otherwise refire this.
  }, [userId, coreReload])

  // Slice 3A (ADR 0024 D6): the Continue card's because — WHY this lesson now, from
  // the lesson's own evidence states (mentor lesson-context). Silent-absent: any
  // failure or nothing-true-to-say renders the card exactly as before.
  const [because, setBecause] = useState("")
  // Canonical lesson state for the resume lesson (state machine, Amendment 2) —
  // the dashboard RENDERS it, never calculates it (owner rule).
  const [resumeState, setResumeState] = useState("")
  // Step 2E — WHERE the learner stopped, derived from the ladder's own facts.
  // Deliberately no elapsed-time input anywhere: continuity is state-driven, so
  // this line is equally true 15 minutes or 5 days later (owner ruling).
  const [resumeWhereLine, setResumeWhereLine] = useState("")
  useEffect(() => {
    const cur = lstate?.resume.current_lesson
    if (!cur || lstate.resume.next_action.act === "all_caught_up") {
      setBecause("")
      setResumeState("")
      setResumeWhereLine("")
      return
    }
    let cancelled = false
    // Read-only: `lessonState`, never `openLesson` — the dashboard must not
    // record an act the learner didn't take.
    Promise.all([
      mentorService.lessonContext(cur.lesson.id),
      progressService.lessonState(cur.lesson.id).catch(() => null),
    ])
      .then(([ctx, st]) => {
        if (cancelled) return
        setBecause(continueBecause(lstate.resume.next_action.reason_code, ctx.skills))
        setResumeState(st?.state || ctx.lesson_state || "")
        setResumeWhereLine(st ? resumeWhere(st.state, st.facts, lstate.resume.next_action.act) : "")
      })
      .catch(() => {
        if (!cancelled) { setBecause(""); setResumeState(""); setResumeWhereLine("") }
      })
    return () => { cancelled = true }
  }, [lstate])

  const act = lstate?.resume.next_action.act
  const card = act ? DASHBOARD_PRIMARY[act].card : null

  return (
    <div className="space-y-8">
      {coreError && <ErrorNotice message={coreError} onRetry={() => setCoreReload((k) => k + 1)} />}

      <InstallPromptBanner />

      {/* 1. LUCY — the hero (owner D-UX-02/04/06, 2026-08-07). ADR 0031: the Dashboard
          answers "what deserves my attention today?", and that answer is the mentor's,
          not a resume button. Lucy is still VOICE ONLY (contract D2) — she gains no CTA
          by moving up, so Today's Journey below remains the sole primary CTA. */}
      <LucyHost />

      {/* 3. Mentor Notes — above the numbers (R1): the mentor speaks before the stats. */}
      {/* `hasActivity` mirrors the tiles' own active/zero branch below, so the empty
          card can never claim "no evidence" beside tiles that show some (owner ruling
          2026-08-05 — the platform never contradicts its own data on one screen). */}
      <LucyMentorHome
        hasActivity={!!lstate && ((lstate.progress[0]?.completed ?? 0) > 0 || lstate.xp.xp > 0 || lstate.streak.days > 0)}
        /* RULING 1: verified journey facts for the no-skill-evidence case. Every value
           here is already rendered elsewhere on this screen, so the card can restate but
           never out-claim it. */
        facts={lstate ? {
          scopeName: lstate.progress[0]?.scope === "platform" ? null : lstate.progress[0]?.name,
          completed: lstate.progress[0]?.completed,
          total: lstate.progress[0]?.total,
          streakDays: lstate.streak.days,
          currentLessonName: lstate.resume.current_lesson?.lesson.name ?? null,
          xp: lstate.xp.xp,
          level: lstate.xp.level,
        } : undefined}
      />

      {/* 2. Today's Mission — ONE quiet line, never a second card (owner Q1, LJX
          Phase A). The card above and the mission's item 1 are the same act by
          construction; this line only adds "and here's today's full set" and opens
          the Learning Journey. Silent-absent on error/warming-up. */}
      {!coreLoading && lstate && <MissionLine />}
      {/* 3. Continue Learning — still the SOLE primary CTA, now answering "where was I?"
          after Lucy has answered "why today?" (owner D-UX-02). */}
      {coreLoading ? (
        <Skeleton className="h-[140px]" />
      ) : lstate && card === "caught_up" ? (
        <section
          className="rounded-xl border border-primary/30 bg-primary/5 p-4 animate-rise"
          data-testid="todays-journey"
        >
          <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">
            🎉 You&apos;re all caught up
          </p>
          <p className="text-sm text-on-surface-variant">
            {lstate.resume.last_completed
              ? `You've finished everything available in ${lstate.resume.last_completed.technology?.name ?? "your track"}.`
              : "You've completed everything available."}
          </p>
          <div className="mt-3">
            <Link
              href={dashboardPrimaryHref("all_caught_up", null)}
              {...mark(true, "all_caught_up")}
              className="inline-flex px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors"
            >
              {JOURNEY_ACTS.all_caught_up.cta}
            </Link>
          </div>
        </section>
      ) : lstate && card === "start_track" ? (
        <section
          className="rounded-xl border border-primary/30 bg-primary/5 p-4 animate-rise"
          data-testid="todays-journey"
        >
          <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">
            {JOURNEY_ACTS[lstate.resume.next_action.act]?.kicker}
          </p>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <h3 className="font-bold text-on-surface text-title-md">
              {DASHBOARD_ZERO.startTrackTitle}
            </h3>
            <Link
              href={dashboardPrimaryHref(
                lstate.resume.next_action.act,
                null,
              )}
              {...mark(true, lstate.resume.next_action.act)}
              className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
            >
              {JOURNEY_ACTS[lstate.resume.next_action.act]?.cta}
            </Link>
          </div>
          <p className="mt-2 text-sm text-on-surface-variant">{DASHBOARD_ZERO.startTrackWhy}</p>
        </section>
      ) : lstate?.resume.current_lesson ? (
        <section
          className="rounded-xl border border-primary/30 bg-primary/5 p-4 animate-rise"
          data-testid="todays-journey"
        >
          <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5 flex items-center gap-2 flex-wrap">
            <span>{JOURNEY_ACTS[lstate.resume.next_action.act]?.kicker}</span>
            {resumeState && LESSON_STATE_LABELS[resumeState] && (
              <span className="normal-case tracking-normal text-[10px] font-bold px-1.5 py-0.5 rounded bg-primary/10 text-primary/90">
                {LESSON_STATE_LABELS[resumeState]}
              </span>
            )}
          </p>
          {/* D7 (owner D-UX-03): the breadcrumb path, the where-line and the because-line
              are GONE. The card was ~40-50% of the viewport to say one thing — "continue
              this". Kicker, title, button. The path is one tap away on the lesson itself,
              and Lucy above already carries the "why". */}
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
            <h3 className="font-bold text-on-surface text-title-md truncate">
              {lstate.resume.current_lesson.lesson.name}
            </h3>
            <Link
              href={dashboardPrimaryHref(
                lstate.resume.next_action.act,
                lstate.resume.next_action.lesson_id ?? lstate.resume.current_lesson.lesson.id,
              )}
              {...mark(true, lstate.resume.next_action.act)}
              className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
            >
              {JOURNEY_ACTS[lstate.resume.next_action.act]?.cta ?? RESUME.cta}
            </Link>
          </div>
        </section>
      ) : null}


      {/* 4. Today's Progress. Sprint 2 R2 (owner 2026-08-05): the zero state is ONE
          quiet line, never a strip of three nothing-tiles (the old block was three
          claims of absence dressed as numbers, and the birthplace of two
          contradictory-copy bugs). Sprint 2 removal: the Completion% tile duplicated
          the path X/Y tile — one fact, one tile (three remain: position · XP · habit,
          each answering "how am I progressing?" differently). */}
      {!coreLoading && lstate && (
        (lstate.progress[0]?.completed ?? 0) === 0 && lstate.xp.xp === 0 && lstate.streak.days === 0 ? (
          <p className="text-sm text-on-surface-variant px-1">{DASHBOARD_ZERO.line}</p>
        ) : (
          <section className="grid grid-cols-1 sm:grid-cols-3 gap-px rounded-xl border border-[#3a4a40]/20 bg-[#3a4a40]/20 overflow-hidden">
            <Stat
              icon={<CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />}
              label={lstate.progress[0]?.scope === "platform" ? "Lessons" : lstate.progress[0].name}
              value={`${lstate.progress[0]?.completed ?? 0}/${lstate.progress[0]?.total ?? 0}`}
              colorClass="text-emerald-400"
            />
            {/* Muted on purpose (owner 3-second-test verdict, 2026-08-05): XP stays —
                it is a real earned number — but it must not out-shout position and
                habit; the amber pulled the eye to the least decision-relevant tile. */}
            <Stat
              icon={<Target className="w-4 h-4 text-on-surface-variant shrink-0" />}
              label={`Level ${lstate.xp.level}`}
              value={`${lstate.xp.xp} XP`}
              colorClass="text-on-surface"
              hint={lstate.xp.title}
            />
            <Stat
              icon={<Flame className="w-4 h-4 text-orange-400 shrink-0" />}
              label="Streak"
              value={`${lstate.streak.days}`}
              colorClass="text-orange-400"
            />
          </section>
        )
      )}

      {/* D9 (owner D-UX-07): the same numbers, said in words. "3/9" is data; "One-third of
          Python Basics complete — 6 lessons remaining" is meaning. It restates only what the
          tiles already show, so it can never contradict them. */}
      {!coreLoading && lstate && progressMeaning(lstate.progress[0]) && (
        <p className="text-sm text-on-surface-variant px-1 -mt-1">
          {progressMeaning(lstate.progress[0])}
        </p>
      )}
      {/* 5. Recent Activity */}
      <LucyTimeline recent={3} />

      {/* Quiet escapes — never primary */}
      {lstate && (
        <div className="flex flex-wrap gap-2">
          {SHORTCUTS.map((q) => {
            const Icon = q.icon
            return (
              <button
                key={q.href}
                type="button"
                onClick={() => router.push(q.href)}
                className="inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/30 bg-[#0f1714]/40 px-3 py-2 text-xs font-bold text-on-surface-variant hover:border-primary/40 hover:text-primary transition-colors"
              >
                <Icon className="w-4 h-4 shrink-0" /> {q.label}
              </button>
            )
          })}
        </div>
      )}

    </div>
  )
}

/* ------------------------------------------------------------------ pieces */

function Stat({
  icon,
  label,
  value,
  colorClass,
  hint,
}: {
  icon: React.ReactNode
  label: string
  value: string
  colorClass: string
  hint?: string
}) {
  return (
    <div className="bg-[#18221d] p-4 sm:p-5" title={hint}>
      <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-on-surface-variant font-semibold">
        {icon} <span className="truncate">{label}</span>
      </div>
      <div className={`text-2xl sm:text-3xl font-extrabold mt-2 ${colorClass}`}>{value}</div>
    </div>
  )
}


