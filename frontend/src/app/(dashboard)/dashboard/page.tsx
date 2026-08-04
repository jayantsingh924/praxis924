/*
 * Praxis924 — learner dashboard (Dashboard IA contract D1–D7).
 *
 * Hierarchy (temporal only — structural content lives on Roadmap):
 *   1. Today's Journey  (Journey Authority consumer — sole primary CTA)
 *   2. Lucy             (voice only — never a destination)
 *   3. Today's Progress
 *   4. Mentor Observations
 *   5. Recent Activity
 *
 * Dashboard never derives or repairs journey state (D7). It renders the effective
 * act from Resume only.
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
  CheckCircle2,
  Target,
  Flame,
  Swords,
  Trophy,
  Users2,
  UserPlus,
  Activity,
  AlertTriangle,
  RotateCw,
  ArrowRight,
} from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { progressService, Achievement } from "../../../services/progress-service"
import { learnerService, LearnerState } from "../../../services/learner-service"
import { mentorService } from "../../../services/mentor-service"
import { continueBecause, JOURNEY_ACTS, LESSON_STATE_LABELS, RESUME, resumeWhere } from "../../../lib/lucy-voice"
import { isInLesson, mark, DASHBOARD_PRIMARY, dashboardPrimaryHref } from "../../../services/journey-service"
import { socialService, LeaderboardEntry } from "../../../services/social-service"
import { extractError } from "../../../services/admin-service"
import { AchievementGrid } from "../../../components/achievement-badge"
import { timeAgo } from "../../../components/chat-avatar"
import { InstallPromptBanner } from "../../../components/install-prompt-banner"
import { LucyHost } from "../../../components/lucy-host"
import { LucyMentorHome } from "../../../components/lucy-mentor-home"
import { LucyTimeline } from "../../../components/lucy-timeline"
import { DASHBOARD_CREDO, DASHBOARD_ZERO } from "../../../lib/lucy-voice"

/**
 * Quiet chips only — never primary (contract D3). Roadmap is the structural escape;
 * Mock Interview is a side tool. No curriculum browser here (R5).
 */
const SHORTCUTS = [
  { label: "Your Roadmap", href: "/roadmap", icon: Map },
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

  const act = lstate?.resume.next_action.act
  const card = act ? DASHBOARD_PRIMARY[act].card : null

  return (
    <div className="space-y-8">
      {coreError && <ErrorNotice message={coreError} onRetry={() => setCoreReload((k) => k + 1)} />}

      <InstallPromptBanner />

      {/* 1. Today's Journey — sole primary CTA (contract D3 / D5: above the fold) */}
      {coreLoading ? (
        <Skeleton className="h-[140px]" />
      ) : lstate && card === "caught_up" ? (
        <section
          className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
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
          className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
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
          className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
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
          {resumeWhereLine && (
            <p className="mt-2 text-sm text-on-surface">{resumeWhereLine}</p>
          )}
          {because && !(resumeWhereLine && isInLesson(lstate.resume.next_action)) && (
            <p className="mt-1 text-xs text-on-surface-variant/80">{because}</p>
          )}
        </section>
      ) : null}

      {/* 2. Lucy — voice only (contract D2) */}
      <LucyHost />

      {/* 3. Today's Progress */}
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

      {/* 4. Mentor Observations */}
      <LucyMentorHome />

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

      {/* Social — deferred, one panel at a time */}
      <section className="animate-rise" style={{ animationDelay: "240ms" }}>
        <div className="flex gap-1 overflow-x-auto border-b border-[#3a4a40]/20 mb-5">
          {TABS.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              aria-selected={tab === key}
              role="tab"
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

        <div key={tab} className="animate-fade min-h-[240px] sm:min-h-[280px]">
          {tab === "leaderboard" && <LeaderboardPanel section={board} onFindPeers={() => router.push("/messages")} />}
          {tab === "badges" && <BadgesPanel section={badges} onViewAll={() => router.push("/progress")} />}
        </div>
      </section>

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
