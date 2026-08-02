/*
 * Praxis924 — learner dashboard.
 *
 * Layout intent: one focused column with a clear reading order —
 * greeting → primary action → progress strip → library → deferred social.
 * The page used to render ~17 card surfaces of equal visual weight (a fake
 * `lg:`-only right rail among them), which read as a wall. Achievements,
 * leaderboard and activity now live behind tabs and each fetches only when its
 * tab is first opened, so first paint costs 3 parallel requests instead of
 * 5 + one-per-followed-user across three waterfall waves.
 *
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import Link from "next/link"
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import {
  BookOpen,
  Map,
  ChevronRight,
  Boxes,
  CheckCircle2,
  Target,
  Flame,
  Swords,
  ArrowRight,
  Trophy,
  Users2,
  UserPlus,
  Activity,
  Code2,
  AlertTriangle,
  RotateCw,
} from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { contentService } from "../../../services/content-service"
import { progressService, Achievement } from "../../../services/progress-service"
import { learnerService, LearnerState } from "../../../services/learner-service"
import { mentorService } from "../../../services/mentor-service"
import { continueBecause, JOURNEY_ACTS, LESSON_STATE_LABELS, RESUME, resumeWhere } from "../../../lib/lucy-voice"
import { isInLesson, mark, DASHBOARD_CARD } from "../../../services/journey-service"
import { socialService, LeaderboardEntry } from "../../../services/social-service"
import type { Technology } from "../../../services/admin-service"
import { extractError } from "../../../services/admin-service"
import { AchievementGrid } from "../../../components/achievement-badge"
import { timeAgo } from "../../../components/chat-avatar"
import { InstallPromptBanner } from "../../../components/install-prompt-banner"
import { LucyHost } from "../../../components/lucy-host"
import { LucyMentorHome } from "../../../components/lucy-mentor-home"
import { LucyLearningMap } from "../../../components/lucy-learning-map"
import { LucyTimeline } from "../../../components/lucy-timeline"
import { DASHBOARD_CREDO, DASHBOARD_ZERO } from "../../../lib/lucy-voice"

// Skeleton counts must match these, or the page reflows as it settles.
const TECH_PREVIEW = 4

/**
 * Shortcuts — quiet chips, not card surfaces (owner rework 2026-07-30). The old
 * goal-configured "primary action" panel duplicated the hero's CTA ("Start
 * Learning" twice on one screen) and read as a placeholder; the Mentor OS DNA it
 * gestured at (today's lesson, mastery, evidence) is real content above. Chat is
 * absent on purpose: the host's "Ask Lucy" link is the way in.
 */
const SHORTCUTS = [
  { label: "Your Roadmap", href: "/roadmap", icon: Map },
  { label: "Browse Lessons", href: "/learn", icon: BookOpen },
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

function EmptyState({ icon: Icon, children }: { icon: typeof Users2; children: React.ReactNode }) {
  return (
    <div className="text-center py-10 px-4">
      <Icon className="w-8 h-8 mx-auto mb-3 text-on-surface-variant opacity-40" />
      <div className="text-sm text-on-surface-variant">{children}</div>
    </div>
  )
}

/**
 * Fetches once, the first time `enabled` flips true, and caches the result for
 * the life of the page. Backs the tab panels: switching away and back must not
 * refetch, so `enabled` is latched by the caller rather than tracking the
 * currently-visible tab.
 */
function useLazySection<T>(load: () => Promise<T>, enabled: boolean) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  // Held in a ref so an inline arrow from the caller can't re-trigger the fetch
  // on every parent render.
  const loadRef = useRef(load)
  loadRef.current = load

  useEffect(() => {
    if (!enabled) return
    let cancelled = false
    setLoading(true)
    setError(null)
    loadRef.current()
      .then((d) => { if (!cancelled) setData(d) })
      .catch((e) => { if (!cancelled) setError(extractError(e, "Couldn't load this")) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [enabled, attempt])

  const retry = useCallback(() => setAttempt((a) => a + 1), [])
  return { data, loading, error, retry }
}

/* -------------------------------------------------------------------- page */

// The social activity feed is gone (owner IA pass): peer activity reflects other
// people's behaviour, not this learner's model — it earned no dashboard space.
// The reflective slot it occupied is Mentor Notes (LucyMentorHome's empty card).
type TabKey = "leaderboard" | "badges"

const TABS: { key: TabKey; label: string; icon: typeof Users2 }[] = [
  { key: "leaderboard", label: "Leaderboard", icon: Users2 },
  { key: "badges", label: "Badges", icon: Trophy },
]

export default function DashboardPage() {
  const router = useRouter()
  const user = useAuthStore((s) => s.user)
  const userId = user?.id

  const [techs, setTechs] = useState<Technology[]>([])
  const [techsTotal, setTechsTotal] = useState(0)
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
        const [techList, learnerState] = await Promise.all([
          contentService.listTechnologies(),
          learnerService.getState(),
        ])
        if (cancelled) return
        setTechs(techList.slice(0, TECH_PREVIEW))
        setTechsTotal(techList.length)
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
        setResumeWhereLine(st ? resumeWhere(st.state, st.facts) : "")
      })
      .catch(() => {
        if (!cancelled) { setBecause(""); setResumeState(""); setResumeWhereLine("") }
      })
    return () => { cancelled = true }
  }, [lstate])

  const [tab, setTab] = useState<TabKey>("leaderboard")
  // Latched: a tab that has ever been opened stays fetch-enabled, so its panel
  // keeps its data when you switch away.
  const [opened, setOpened] = useState<TabKey[]>(["leaderboard"])
  useEffect(() => {
    setOpened((prev) => (prev.includes(tab) ? prev : [...prev, tab]))
  }, [tab])

  const ready = mounted && !!userId
  const board = useLazySection<LeaderboardEntry[]>(socialService.leaderboard, ready && opened.includes("leaderboard"))
  const badges = useLazySection<Achievement[]>(progressService.getAchievements, ready && opened.includes("badges"))

  return (
    <div className="space-y-8">
      {/* Lucy hosts, ACTION-FIRST (owner rework 2026-07-30): short greeting, today's
          plan as the page's centre of gravity, Lucy present beside it. The
          introduction happened in onboarding; this page answers "what do I do today". */}
      <LucyHost />

      {coreError && <ErrorNotice message={coreError} onRetry={() => setCoreReload((k) => k + 1)} />}

      <InstallPromptBanner />

      {/* S3-2/3/4: the week narrated from evidence, technology readiness (D-4), and
          the deterministic weekly digest. Each card is honestly absent without data. */}
      <LucyMentorHome />

      {/* Phase B (owner): the LEARNING MAP — the learner model itself, per-skill,
          verbatim from /practice/skills. Orientation before action: the learner sees
          where they are before choosing where to go. */}
      <LucyLearningMap />

      {/* S4-1: a recent slice of the mentor timeline (full history lives on /progress). */}
      <LucyTimeline recent={3} />

      {/* Progress strip — one object with four readings, not four cards */}
      {coreLoading ? (
        // Two stacked rows at the 2-col mobile breakpoint, one row from sm: up —
        // a flat h-[92px] matches the desktop strip but collapses to half height
        // on a phone, so the page jumps as it settles.
        <Skeleton className="h-[185px] sm:h-[92px]" />
      ) : lstate ? (
        <>
          {/* Continue your track — renders the canonical Resume object verbatim (ADR 0021).
              The server decides where the learner resumes; this card only paints it. Two shapes:
              a lesson to continue, OR the terminal all_caught_up state (no lesson, but it must
              still be acknowledged — the learner who finished everything gets a card, not silence). */}
          {DASHBOARD_CARD[lstate.resume.next_action.act] === "caught_up" ? (
            <section
              className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
              style={{ animationDelay: "90ms" }}
            >
              <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">
                🎉 You&apos;re all caught up
              </p>
              <p className="text-sm text-on-surface-variant">
                {lstate.resume.last_completed
                  ? `You've finished everything available in ${lstate.resume.last_completed.technology?.name ?? "your track"}. Explore more or review what you've learned.`
                  : "You've completed everything available. Explore more or review what you've learned."}
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                <Link
                  href="/learn"
                  className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors"
                >
                  Explore more
                </Link>
                <Link
                  href="/progress"
                  className="px-4 py-2 rounded-lg border border-[#3a4a40]/30 text-on-surface-variant font-bold text-sm hover:text-primary transition-colors"
                >
                  Review progress
                </Link>
              </div>
            </section>
          ) : DASHBOARD_CARD[lstate.resume.next_action.act] === "start_track" ? (
            /* The learner has not chosen a track yet — a SUPPORTED state since the
               onboarding rulings (R1/R2), not an error. It used to fall through to `null`,
               so the one screen that is supposed to say what matters today said nothing at
               all. The Journey Authority was right; the dashboard simply had no rendering
               for an act it could receive. */
            <section
              className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
              style={{ animationDelay: "90ms" }}
            >
              <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">
                {JOURNEY_ACTS[lstate.resume.next_action.act]?.kicker}
              </p>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-bold text-on-surface text-title-md">
                  {DASHBOARD_ZERO.startTrackTitle}
                </h3>
                <Link
                  href="/onboarding"
                  {...mark(true, lstate.resume.next_action.act)}
                  className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
                >
                  {JOURNEY_ACTS[lstate.resume.next_action.act]?.cta}
                </Link>
              </div>
              <p className="mt-2 text-sm text-on-surface-variant">{DASHBOARD_ZERO.startTrackWhy}</p>
            </section>
          ) : lstate.resume.current_lesson ? (
            <section
              className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
              style={{ animationDelay: "90ms" }}
            >
              <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5 flex items-center gap-2 flex-wrap">
                {/* The Journey Authority names the act; this renders it. The five-way
                    `resume_reason` ternary that used to live here is DELETED, not
                    fallback'd — it is what told a learner who had finished reading to
                    "Continue where you left off", because `continue_lesson` was the
                    finest word Resume had. */}
                <span>{JOURNEY_ACTS[lstate.resume.next_action.act]?.kicker}</span>
                {/* The canonical state, rendered verbatim (never calculated here). */}
                {resumeState && LESSON_STATE_LABELS[resumeState] && (
                  <span className="normal-case tracking-normal text-[10px] font-bold px-1.5 py-0.5 rounded bg-primary/10 text-primary/90">
                    {LESSON_STATE_LABELS[resumeState]}
                  </span>
                )}
              </p>
              <p className="text-sm text-on-surface-variant truncate">
                {[lstate.resume.current_lesson.technology?.name,
                  lstate.resume.current_lesson.domain?.name,
                  lstate.resume.current_lesson.path?.name]
                  .filter(Boolean)
                  .join(" ▸ ")}
              </p>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                <h3 className="font-bold text-on-surface text-title-md truncate">
                  {lstate.resume.current_lesson.lesson.name}
                </h3>
                {/* The act decides the words AND the destination. `next_action.lesson_id`
                    is where the act happens, which is not always the lesson on this card:
                    a `next_lesson` act points at the one after it. */}
                <Link
                  href={`/learn/lessons/${lstate.resume.next_action.lesson_id ?? lstate.resume.current_lesson.lesson.id}`}
                  {...mark(true, lstate.resume.next_action.act)}
                  className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
                >
                  {JOURNEY_ACTS[lstate.resume.next_action.act]?.cta ?? RESUME.cta}
                </Link>
              </div>
              {/* Step 2E — the card answers three questions, in order (owner ruling):
                  WHERE did we stop · WHY is this the next step · Continue.
                  Line 1 comes from the ladder's facts, line 2 from the engine; both
                  are absent when there is nothing true to say. */}
              {resumeWhereLine && (
                <p className="mt-2 text-sm text-on-surface">{resumeWhereLine}</p>
              )}
              {/* One line per question. When the learner is resuming THIS lesson,
                  "why it's next" collapses into "where you stopped" — printing both
                  gave two sentences that both said "partway through". The because
                  line survives for every other reason, where it answers a genuinely
                  different question (why THIS lesson at all). */}
              {because && !(resumeWhereLine && isInLesson(lstate.resume.next_action)) && (
                <p className="mt-1 text-xs text-on-surface-variant/80">{because}</p>
              )}
            </section>
          ) : null}
          {/* Quiet shortcuts — reachability without card surfaces (owner rework). */}
          <div className="flex flex-wrap gap-2">
            {SHORTCUTS.map((q) => {
              const Icon = q.icon
              return (
                <button
                  key={q.href}
                  onClick={() => router.push(q.href)}
                  className="inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/30 bg-[#0f1714]/40 px-3 py-2 text-xs font-bold text-on-surface-variant hover:border-primary/40 hover:text-primary transition-colors"
                >
                  <Icon className="w-4 h-4 shrink-0" /> {q.label}
                </button>
              )
            })}
          </div>
        </>
      ) : null}

      {/* Library */}
      <section className="animate-rise" style={{ animationDelay: "180ms" }}>
        <div className="flex items-center justify-between mb-4 gap-2">
          <h2 className="text-lg font-bold text-on-surface min-w-0 truncate">Learning Library</h2>
          {!coreLoading && techsTotal > 0 && (
            <button
              onClick={() => router.push("/learn")}
              className="shrink-0 text-xs text-primary font-bold hover:underline whitespace-nowrap"
            >
              View all {techsTotal > techs.length ? `(${techsTotal})` : ""}
            </button>
          )}
        </div>

        {coreLoading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: TECH_PREVIEW }).map((_, i) => (
              <Skeleton key={i} className="h-[104px]" />
            ))}
          </div>
        ) : techs.length === 0 ? (
          <div className="rounded-2xl border border-[#3a4a40]/20 bg-[#18221d]/50">
            <EmptyState icon={Boxes}>No learning content is available yet.</EmptyState>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {techs.map((t) => (
              <button
                key={t.id}
                onClick={() => router.push(`/learn/${t.slug}`)}
                // `lift` (globals.css) is the app's card-hover idiom, used by
                // /progress and /roadmap. It owns the transition property, so it
                // replaces transition-all rather than stacking with it.
                className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 lift hover:border-primary/40 group"
              >
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-bold text-on-surface truncate">{t.name}</h3>
                  <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors shrink-0" />
                </div>
                <p className="text-xs text-on-surface-variant mt-2 line-clamp-2">
                  {t.description || "Explore learning roadmaps and paths"}
                </p>
              </button>
            ))}
          </div>
        )}
      </section>

      {/* RECORDS — demoted below the model on purpose (owner: the hero surface was
          mixing two worlds; Mentor OS believes and directs up top, XP/streak/social
          are trailing records down here, one philosophy per half). */}
      {!coreLoading && lstate && (
        (lstate.progress[0]?.completed ?? 0) === 0 && lstate.xp.xp === 0 && lstate.streak.days === 0 ? (
          <section className="grid grid-cols-3 gap-px rounded-xl border border-[#3a4a40]/20 bg-[#3a4a40]/20 overflow-hidden">
            <Stat
              icon={<Target className="w-4 h-4 text-primary shrink-0" />}
              label={DASHBOARD_ZERO.evidenceLabel}
              value={DASHBOARD_ZERO.evidenceValue}
              colorClass="text-on-surface"
            />
            <Stat
              icon={<BookOpen className="w-4 h-4 text-primary shrink-0" />}
              label={DASHBOARD_ZERO.insightLabel}
              value={DASHBOARD_ZERO.insightValue}
              colorClass="text-on-surface"
            />
            <Stat
              icon={<Flame className="w-4 h-4 text-primary shrink-0" />}
              label={DASHBOARD_ZERO.consistencyLabel}
              value={DASHBOARD_ZERO.consistencyValue}
              colorClass="text-on-surface"
            />
          </section>
        ) : (
          <section className="grid grid-cols-2 sm:grid-cols-4 gap-px rounded-xl border border-[#3a4a40]/20 bg-[#3a4a40]/20 overflow-hidden">
            {/* Primary progress = the learner's TRACK scope (server-ordered first), never platform. */}
            <Stat
              icon={<CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />}
              label={lstate.progress[0]?.scope === "platform" ? "Lessons" : lstate.progress[0].name}
              value={`${lstate.progress[0]?.completed ?? 0}/${lstate.progress[0]?.total ?? 0}`}
              colorClass="text-emerald-400"
            />
            <Stat
              icon={<BookOpen className="w-4 h-4 text-primary shrink-0" />}
              label="Completion"
              value={`${lstate.progress[0]?.pct ?? 0}%`}
              colorClass="text-primary"
            />
            <Stat
              icon={<Target className="w-4 h-4 text-amber-400 shrink-0" />}
              label={`Level ${lstate.xp.level}`}
              value={`${lstate.xp.xp} XP`}
              colorClass="text-amber-400"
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

      {/* Social — deferred, one panel at a time */}
      <section className="animate-rise" style={{ animationDelay: "240ms" }}>
        <div className="flex gap-1 overflow-x-auto border-b border-[#3a4a40]/20 mb-5">
          {TABS.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              aria-selected={tab === key}
              role="tab"
              // flex-1 below sm: the three labels total ~363px of intrinsic
              // width against ~343px of content at 375px, so left to themselves
              // they overflow into a sideways scroll. Equal thirds fit; from sm:
              // up they size to their content so they don't stretch oddly wide.
              className={`flex-1 sm:flex-none inline-flex items-center justify-center gap-2 px-2 sm:px-4 py-3 text-sm font-bold whitespace-nowrap border-b-2 -mb-px transition-colors ${
                tab === key
                  ? "border-primary text-primary"
                  : "border-transparent text-on-surface-variant hover:text-on-surface"
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" /> {label}
            </button>
          ))}
        </div>

        {/*
          `key={tab}` remounts on switch so .animate-fade (globals.css — the
          project's tab-swap fade) replays each time; no refetch happens, since
          the data lives in the page-level hooks above. min-h keeps the three
          panels close enough in height that switching doesn't lurch the page —
          they hold very different row counts.
        */}
        <div key={tab} className="animate-fade min-h-[240px] sm:min-h-[280px]">
          {tab === "leaderboard" && <LeaderboardPanel section={board} onFindPeers={() => router.push("/messages")} />}
          {tab === "badges" && <BadgesPanel section={badges} onViewAll={() => router.push("/progress")} />}
        </div>
      </section>

      {/* The system's one-line self-explanation — Mentor OS's promise, stated once,
          quietly, where the learner ends the page. */}
      <p className="text-center text-xs text-on-surface-variant/50 pb-2">{DASHBOARD_CREDO}</p>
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

type Section<T> = ReturnType<typeof useLazySection<T>>

function PanelShell<T>({ section, children }: { section: Section<T>; children: (data: T) => React.ReactNode }) {
  // Row-shaped rather than one h-[240px] block: both the activity feed and the
  // leaderboard render a list of ~72px rows, so this settles into the real
  // content instead of snapping from a slab to a list.
  if (section.loading) {
    return (
      <div className="space-y-2">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-[72px]" />
        ))}
      </div>
    )
  }
  if (section.error) return <ErrorNotice message={section.error} onRetry={section.retry} />
  if (!section.data) return null
  return <>{children(section.data)}</>
}

function LeaderboardPanel({ section, onFindPeers }: { section: Section<LeaderboardEntry[]>; onFindPeers: () => void }) {
  return (
    <PanelShell section={section}>
      {(entries) =>
        // A board of one is just you — there's nothing to rank against yet.
        entries.length <= 1 ? (
          <EmptyState icon={Users2}>
            You aren&apos;t following anyone yet.
            <div>
              <button
                onClick={onFindPeers}
                className="mt-4 inline-flex items-center gap-1.5 bg-primary/10 border border-primary/20 text-primary hover:bg-primary/20 font-bold px-3 py-2 rounded-lg text-xs transition-colors"
              >
                <UserPlus className="w-3.5 h-3.5" /> Follow Friends
              </button>
            </div>
          </EmptyState>
        ) : (
          <div className="space-y-2">
            {entries.map((entry, idx) => (
              <div
                key={entry.user.id}
                className={`flex items-center justify-between gap-3 p-4 rounded-xl border transition-all ${
                  entry.is_self ? "border-primary/30 bg-primary/5" : "border-[#3a4a40]/20 bg-[#18221d]"
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span className="text-sm font-bold text-on-surface-variant w-5 shrink-0">{idx + 1}</span>
                  {entry.user.avatar_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={entry.user.avatar_url}
                      alt={entry.user.full_name}
                      className="w-9 h-9 rounded-full border border-primary/15 object-cover shrink-0"
                    />
                  ) : (
                    <div className="w-9 h-9 rounded-full bg-[#233029] border border-[#3a4a40]/20 flex items-center justify-center text-sm font-bold text-primary shrink-0">
                      {entry.user.full_name.charAt(0)}
                    </div>
                  )}
                  <div className="min-w-0">
                    <div className="text-sm font-bold text-on-surface truncate">
                      {entry.user.full_name}
                      {entry.is_self && (
                        <span className="ml-2 text-xs font-bold text-primary/80 uppercase tracking-wider">You</span>
                      )}
                    </div>
                    <div className="text-xs text-on-surface-variant truncate">
                      {entry.progress.lessons_completed} lessons done
                    </div>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="text-sm font-bold text-primary">{entry.progress.completion_pct}%</div>
                  {entry.progress.streak_days > 0 && (
                    <div className="text-xs text-orange-400 flex items-center gap-0.5 justify-end">
                      <Flame className="w-3 h-3 fill-orange-400" />
                      {entry.progress.streak_days}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )
      }
    </PanelShell>
  )
}

function BadgesPanel({ section, onViewAll }: { section: Section<Achievement[]>; onViewAll: () => void }) {
  return (
    <PanelShell section={section}>
      {(achievements) =>
        achievements.length === 0 ? (
          <EmptyState icon={Trophy}>No badges to earn yet — check back once you&apos;ve started a lesson.</EmptyState>
        ) : (
          <div className="rounded-xl border border-[#3a4a40]/20 bg-[#18221d] p-4 sm:p-5">
            {/* Full-bleed panel, not the narrow rail this grid defaults to. */}
            <AchievementGrid achievements={achievements} width="wide" />
            <button
              onClick={onViewAll}
              className="w-full text-center text-xs font-bold text-primary hover:underline flex items-center justify-center gap-1 mt-4"
            >
              View full progress <ArrowRight className="w-3 h-3" />
            </button>
          </div>
        )
      }
    </PanelShell>
  )
}
