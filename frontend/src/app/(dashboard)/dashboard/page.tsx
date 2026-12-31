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
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import Link from "next/link"
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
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
import { useAuthStore } from "@/shared/session/use-auth-store"
import { progressService } from "@/domains/learning/api/progress-service"
import { learnerService, LearnerState } from "@/domains/learning/api/learner-service"
import { mentorService, Mission } from "@/domains/mentor/api/mentor-service"
import { goalPathService } from "@/domains/learning/api/goal-path-service"
import { continueBecause, JOURNEY_ACTS, LESSON_STATE_LABELS, RESUME, resumeWhere } from "@/domains/mentor/lib/lucy-voice"
import { progressMeaning } from "@/domains/learning/lib/progress-meaning"
import { isInLesson, mark, DASHBOARD_PRIMARY, dashboardPrimaryHref, JourneyAct } from "@/domains/learning/api/journey-service"
import { extractError } from "@/shared/api/errors"
import { InstallPromptBanner } from "@/shared/pwa/install-prompt-banner"
import { LucyHost } from "@/domains/mentor/components/lucy-host"
import { LucyMentorHome } from "@/domains/mentor/components/lucy-mentor-home"
import { MissionLine } from "@/domains/learning/components/mission-today"
import { DiagnosticPanel } from "@/domains/learning/components/diagnostic-panel"
import { LessonsNotReady } from "@/domains/learning/components/lessons-not-ready"
import { LucyTimeline } from "@/domains/mentor/components/lucy-timeline"
import { DASHBOARD_ZERO } from "@/domains/mentor/lib/lucy-voice"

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
  // Assessment gating. `assessmentPending` is REPORTED by the diagnostic panel, never
  // re-derived here — the dashboard surfaces the next action, it does not diagnose.
  const [assessmentPending, setAssessmentPending] = useState(false)
  // Below md the Mentor Notes card moves under the primary act (see where it renders).
  // null until measured, so the card mounts ONCE in its final place — never at the top for
  // a frame and then again lower down (that remount refetched the notes).
  const [narrow, setNarrow] = useState<boolean | null>(null)
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 767px)")
    setNarrow(mq.matches)
    const onChange = (e: MediaQueryListEvent) => setNarrow(e.matches)
    mq.addEventListener("change", onChange)
    return () => mq.removeEventListener("change", onChange)
  }, [])
  // Reuses the page's existing reload counter, so evidence arriving from the assessment
  // recomputes learner state (and with it Today's Mission) instead of leaving a plan that was
  // built before the learner told us anything.
  // Quietly: the skeletons would unmount the skill check after every answer, closing it and
  // losing the result it had just shown.
  const quietReload = useRef(false)
  const loadCore = useCallback(() => { quietReload.current = true; setCoreReload((n) => n + 1) }, [])

  useEffect(() => {
    if (!userId) return
    let cancelled = false
    ;(async () => {
      if (!quietReload.current) setCoreLoading(true)
      quietReload.current = false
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
  // `next_action` is the LEGACY, track-based Journey Authority (`journey_authority.for_journey`
  // via `learner_state.resume()`) — it has no concept of an active goal, and unlike
  // `MissionLine` (which goes through `mission_composer`'s goal-aware override) it is used
  // HERE verbatim. Same rule `/journey` already applies (`goalFirst`, current_journey.resolve())
  // — an active goal owns the journey, so the legacy card stays silent rather than compete.
  //
  // CORRECTION (2026-08-26): this used to suppress ONLY `act === "start_track"`, on the theory
  // that was the one legacy act a goal-first learner could hit. Reproduced in the browser: a
  // learner who had earlier read a FastAPI lesson under a since-abandoned Skill Enhancement
  // track, then redid onboarding into an Interview Prep goal with NO FastAPI requirement, still
  // got `next_action.act = "finish_reading"` pointing at that old lesson (`off_journey: true`
  // in the raw resume payload) — a value the old check never covered, so branch 3 below
  // ("Continue Learning") rendered it as if it were live guidance. Historical activity is real
  // and stays in the learner's evidence; it just may not pose as TODAY'S mission once a goal
  // owns the journey. `MissionLine` already resolves the correct next act for a goal-first
  // learner (including the "off-journey lesson -> goal's own first act" override) — so this
  // legacy card is now blanket-silent whenever a goal owns the journey, for EVERY act, not
  // just one. It never duplicated Mission Line's job for a goal-first learner in the first
  // place; it always read a different, ungated authority.
  const goalFirst = lstate?.current_journey?.kind === "goal"
  const card = act && !goalFirst ? DASHBOARD_PRIMARY[act].card : null

  // GOAL-AWARE PRIMARY (STEP 11, 2026-09-02): `mission_composer`'s item 1 has ALWAYS been
  // goal-aware (the Authority's act, overridden onto the goal's own next action when
  // off-journey) — what was missing was RENDERING it as a marked, actionable primary.
  // `MissionLine` fetches the same `/mentor/mission` but only ever renders a quiet,
  // unmarked text summary linking to `/journey`; the big Continue card above is
  // unconditionally suppressed for `goalFirst`. Net result, confirmed live: a goal-first
  // learner PAST assessment with a real teachable lesson waiting got ZERO marked primary
  // CTA — worse than the assessment-gate case (already fixed). Fetched here (not lifted
  // out of `MissionLine`, which has no other caller) so this card and the quiet summary
  // line stay two independent renderers of the one Authority fact, same pattern as the
  // legacy Continue card and `MissionLine` before it.
  const [mission, setMission] = useState<Mission | null>(null)
  useEffect(() => {
    if (!lstate || !goalFirst) { setMission(null); return }
    let cancelled = false
    mentorService.mission().then((m) => { if (!cancelled) setMission(m) }).catch(() => {})
    return () => { cancelled = true }
  }, [lstate, goalFirst, coreReload])
  const goalItem1 = goalFirst && !assessmentPending ? mission?.items[0] ?? null : null
  // NOTHING TO DO YET. `mission_composer` only puts a content gap first when the goal has no
  // lesson and nothing to validate, i.e. the learner cannot act on this page at all. That has
  // to read as plainly as possible: "Today's mission · 1 item" next to a "Content coming
  // soon" card read as a task, and "the admin content queue" was our word, not theirs. The
  // goal path is read once here only to name EVERY waiting skill (must-have first), not just
  // the first one the mission happened to pick.
  const nothingToDoYet = goalItem1?.act === "content_gap"
  // D5 (2026-12-20): onboarding is done but there is no lesson to offer. The Authority says
  // so directly now (it used to say `start_track`, which looped the learner through
  // /onboarding). Rendered with the same "waiting for lessons" card as a content gap.
  const emptyJourney = act === "empty_journey" && !goalItem1?.lesson_id
  const [waitingSkills, setWaitingSkills] = useState<string[]>([])
  useEffect(() => {
    if (!nothingToDoYet && !emptyJourney) { setWaitingSkills([]); return }
    let cancelled = false
    goalPathService.current()
      .then((gp) => {
        if (cancelled) return
        const must = new Set(gp.gaps.filter((g) => g.priority === "high").map((g) => g.skill_id))
        const names = gp.path
          .filter((i) => i.action === "content_gap" && i.skill_name)
          .sort((a, b) => Number(must.has(b.skill_id || "")) - Number(must.has(a.skill_id || "")))
          .map((i) => i.skill_name as string)
        setWaitingSkills(Array.from(new Set(names)))
      })
      .catch(() => { if (!cancelled) setWaitingSkills([]) })
    return () => { cancelled = true }
  }, [nothingToDoYet, emptyJourney, coreReload])
  // `progress[0]` is PATH-scoped — whichever legacy track path the learner most recently
  // touched, same authority as the "Continue Learning" card above and the same defect class:
  // reproduced in the browser (2026-08-27) as "BUILDING REST APIS WITH FASTAPI · 1/7" in both
  // the position tile AND Mentor Notes, for a learner on an active Interview Prep goal with
  // NO FastAPI requirement. Historical evidence (the completed lesson, the XP) is real and
  // stays — it just may not brand itself with an abandoned track's identity once a goal owns
  // the journey. For a goal-first learner the position tile falls back to the PLATFORM-wide
  // scope (an honest, track-agnostic "N/M lessons" — never invented, already computed
  // server-side) instead of the legacy path identity; XP and streak are learner-level facts
  // and are untouched either way.
  const platformProgress = lstate?.progress.find((p) => p.scope === "platform")
  const positionProgress = goalFirst ? platformProgress : lstate?.progress[0]
  const mentorCurrentLesson = goalFirst ? null : lstate?.resume.current_lesson?.lesson.name ?? null
  // GOAL-SCOPED PROGRESS (STEP 11): `positionProgress` above answers "how much of the whole
  // curriculum have you touched" ("N/154 lessons") — never "2/8 requirements proven for
  // THIS goal", the number a learner with an active goal actually asked for. Kept as its
  // OWN value (not folded into `positionProgress`, whose `scope` is a closed union the Goal
  // Journey has no business joining) and sourced from `lstate.journey`
  // (`current_journey.resolve()`'s own per-skill `done`/`total`/`completed` — the SAME
  // field `/journey`'s chapter already renders, not a second calculation). `total` counts
  // every required skill; `done` counts completed ones (an already-proven skill carries
  // `completed: true` with `total: 0`, same as a fully-learned one).
  const goalProgress = goalFirst && lstate?.journey?.length
    ? { completed: lstate.journey.filter((p) => p.completed).length, total: lstate.journey.length }
    : null

  // 3. Mentor Notes — above the numbers (R1): the mentor speaks before the stats.
  const mentorNotes = (
    <LucyMentorHome
      hasActivity={!!lstate && ((goalProgress?.completed ?? positionProgress?.completed ?? 0) > 0 || lstate.xp.xp > 0 || lstate.streak.days > 0)}
      /* RULING 1: verified journey facts for the no-skill-evidence case. Every value
         here is already rendered elsewhere on this screen, so the card can restate but
         never out-claim it. `goalProgress` wins when present — Mentor Notes must not say
         "0 of 154" beside a Today's Progress tile that (below) says "2 of 8 requirements". */
      facts={lstate ? {
        counts: goalProgress ? "requirements" : "lessons",
        scopeName: positionProgress?.scope === "platform" ? null : positionProgress?.name,
        completed: goalProgress?.completed ?? positionProgress?.completed,
        total: goalProgress?.total ?? positionProgress?.total,
        streakDays: lstate.streak.days,
        currentLessonName: mentorCurrentLesson,
        xp: lstate.xp.xp,
        level: lstate.xp.level,
      } : undefined}
    />
  )

  return (
    <div className="space-y-8">
      {coreError && <ErrorNotice message={coreError} onRetry={() => setCoreReload((k) => k + 1)} />}

      <InstallPromptBanner />

      {/* 1. LUCY — the hero (owner D-UX-02/04/06, 2026-08-07). ADR 0031: the Dashboard
          answers "what deserves my attention today?", and that answer is the mentor's,
          not a resume button. Lucy is still VOICE ONLY (contract D2) — she gains no CTA
          by moving up, so Today's Journey below remains the sole primary CTA. */}
      <LucyHost />

      {/* 3. Mentor Notes (desktop) — above the numbers (R1): the mentor speaks before the stats. */}
      {/* `hasActivity` mirrors the tiles' own active/zero branch below, so the empty
          card can never claim "no evidence" beside tiles that show some (owner ruling
          2026-08-05 — the platform never contradicts its own data on one screen). */}
      {narrow === false && mentorNotes}

      {/* 2. Today's Mission — ONE quiet line, never a second card (owner Q1, LJX
          Phase A). The card above and the mission's item 1 are the same act by
          construction; this line only adds "and here's today's full set" and opens
          the Learning Journey. Silent-absent on error/warming-up. */}
      {/* ASSESSMENT FIRST. With an active goal whose skills have no evidence, a lesson
          recommendation is a guess dressed as a plan — Praxis has not yet earned the right to
          say what this learner should study. The SAME panel `/goal` uses is mounted here (no
          second assessment surface, no duplicate state machine); it returns null on its own
          when there is nothing to assess, so this disappears without the dashboard deciding
          anything. Today's Mission resumes the moment evidence exists. */}
      {!coreLoading && lstate && (
        <DiagnosticPanel onAssessed={loadCore} onPending={setAssessmentPending} />
      )}
      {!coreLoading && lstate && !assessmentPending && !nothingToDoYet && !emptyJourney && <MissionLine />}
      {/* 3. Continue Learning — still the SOLE primary CTA, now answering "where was I?"
          after Lucy has answered "why today?" (owner D-UX-02). */}
      {coreLoading ? (
        <Skeleton className="h-[140px]" />
      ) : lstate && emptyJourney && !(goalFirst && goalItem1) ? (
        <section data-testid="todays-journey" className="animate-rise">
          <LessonsNotReady journeyPrimary act="empty_journey" skills={waitingSkills} />
        </section>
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
      ) : lstate?.resume.current_lesson && !goalFirst ? (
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
      ) : goalFirst && goalItem1 ? (
        // GOAL-AWARE PRIMARY (STEP 11) — item 1 IS the Authority's act (mission_composer),
        // just never rendered as a marked, actionable card before this. Three real shapes,
        // never a fourth invented one: a real lesson (`lesson_id` present — read/finish/
        // quiz/practice, whatever the in-lesson act actually is), a validate act (thin
        // evidence, no lesson to open yet), or a content gap (nothing to open, ever, until
        // published — honest "still being built", never a dead link).
        <section
          // The content-gap card frames itself in amber (blocked, not "go"); the other two
          // shapes keep the green "this is your next action" frame.
          className={goalItem1.act === "content_gap" && !goalItem1.lesson_id
            ? "animate-rise"
            : "rounded-xl border border-primary/30 bg-primary/5 p-4 animate-rise"}
          data-testid="todays-journey"
        >
          {goalItem1.lesson_id ? (
            <>
              <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">Your next step</p>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-bold text-on-surface text-title-md truncate">{goalItem1.title}</h3>
                <Link
                  href={`/learn/lessons/${goalItem1.lesson_id}`}
                  {...mark(true, goalItem1.act as JourneyAct)}
                  className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
                >
                  Continue
                </Link>
              </div>
            </>
          ) : goalItem1.act === "content_gap" ? (
            <LessonsNotReady journeyPrimary skills={waitingSkills.length ? waitingSkills : [goalItem1.title]} />
          ) : (
            <>
              <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">Validate your evidence</p>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-bold text-on-surface text-title-md truncate">{goalItem1.title}</h3>
                <Link
                  href="/journey"
                  {...mark(true, goalItem1.act as JourneyAct)}
                  className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
                >
                  Validate
                </Link>
              </div>
            </>
          )}
        </section>
      ) : goalFirst && !assessmentPending && mission?.items.length === 0 && goalProgress && goalProgress.completed === goalProgress.total ? (
        // EVERYTHING PROVEN. No lesson is left to offer, and saying nothing at all read as broken.
        <section className="rounded-xl border border-primary/30 bg-primary/5 p-4 animate-rise" data-testid="todays-journey">
          <h3 className="font-bold text-on-surface text-title-md">You&apos;ve shown every skill Praxis can check for this goal</h3>
          <p className="mt-1 text-sm text-on-surface-variant">No lessons are left on your plan.</p>
          <Link href="/goal" {...mark(true)}
            className="mt-3 inline-flex px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors">
            See your goal
          </Link>
        </section>
      ) : null}

      {/* Mobile: Mentor Notes sit UNDER the primary act. On a 375×667 screen a note above it
          pushed the one thing to do today below the fold (dashboard-ia-runtime D5). R1 still
          holds — the notes stay above the stat tiles; desktop keeps the original order. */}
      {narrow === true && mentorNotes}

      {/* 4. Today's Progress. Sprint 2 R2 (owner 2026-08-05): the zero state is ONE
          quiet line, never a strip of three nothing-tiles (the old block was three
          claims of absence dressed as numbers, and the birthplace of two
          contradictory-copy bugs). Sprint 2 removal: the Completion% tile duplicated
          the path X/Y tile — one fact, one tile (three remain: position · XP · habit,
          each answering "how am I progressing?" differently). */}
      {!coreLoading && lstate && (
        (goalProgress?.completed ?? positionProgress?.completed ?? 0) === 0 && lstate.xp.xp === 0 && lstate.streak.days === 0 ? (
          // The "start learning" zero line contradicts the card above when there is no
          // lesson to start, so the zero line stays quiet in that state.
          nothingToDoYet || emptyJourney ? null : <p className="text-sm text-on-surface-variant px-1">{DASHBOARD_ZERO.line}</p>
        ) : (
          <section className="grid grid-cols-1 sm:grid-cols-3 gap-px rounded-xl border border-[#3a4a40]/20 bg-[#3a4a40]/20 overflow-hidden">
            <Stat
              icon={<CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />}
              label={goalProgress ? "Requirements" : !positionProgress || positionProgress.scope === "platform" ? "Lessons" : positionProgress.name}
              value={goalProgress ? `${goalProgress.completed}/${goalProgress.total}` : `${positionProgress?.completed ?? 0}/${positionProgress?.total ?? 0}`}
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
          tiles already show, so it can never contradict them. Silent for `goalProgress`
          (STEP 11): `progressMeaning` only knows the legacy `ProgressScope` shape (path/
          framework/technology/platform) — feeding it a goal-requirements count it was never
          designed for is exactly how a screen ends up contradicting its own tile above. */}
      {!coreLoading && lstate && !goalProgress && positionProgress && progressMeaning(positionProgress) && (
        <p className="text-sm text-on-surface-variant px-1 -mt-1">
          {progressMeaning(positionProgress)}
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


