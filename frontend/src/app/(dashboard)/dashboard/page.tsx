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
  GraduationCap,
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
import { socialService, LeaderboardEntry, FeedItem } from "../../../services/social-service"
import type { Technology } from "../../../services/admin-service"
import { extractError } from "../../../services/admin-service"
import { AchievementGrid } from "../../../components/achievement-badge"
import { timeAgo } from "../../../components/chat-avatar"
import { InstallPromptBanner } from "../../../components/install-prompt-banner"
import { LucyPresence } from "../../../components/lucy-presence"
import { LucyMentorHome } from "../../../components/lucy-mentor-home"
import { LucyTimeline } from "../../../components/lucy-timeline"

// Skeleton counts must match these, or the page reflows as it settles.
const TECH_PREVIEW = 4
const FEED_PREVIEW = 6

const LINKS = {
  learn: { label: "Browse Lessons", desc: "Structured lessons, basics to advanced", href: "/learn", icon: BookOpen },
  roadmap: { label: "Your Roadmap", desc: "Your personalized week-by-week plan", href: "/roadmap", icon: Map },
  chat: { label: "Lucy — AI Teacher", desc: "Your personal AI teacher. Ask questions, get concepts explained", href: "/chat", icon: GraduationCap },
  mock: { label: "Mock Interview", desc: "Simulate a real technical interview", href: "/mock-interview", icon: Swords },
} as const

type LinkKey = keyof typeof LINKS

const GOAL_CONFIG: Record<string, { tag: string; line: string; primary: LinkKey; order: LinkKey[] }> = {
  interview_prep: { tag: "Interview Prep", line: "Let's get you interview-ready.", primary: "mock", order: ["mock", "roadmap", "learn"] },
  skill_enhancement: { tag: "Skill Enhancement", line: "Time to deepen your mastery.", primary: "roadmap", order: ["roadmap", "learn", "chat"] },
  job_switch: { tag: "Tech Switch", line: "Let's ramp you into your new stack.", primary: "roadmap", order: ["roadmap", "learn", "chat"] },
  certification: { tag: "Certification", line: "Let's get you exam-ready.", primary: "roadmap", order: ["roadmap", "learn", "chat"] },
}
const DEFAULT_GOAL = { tag: "Learning", line: "Pick up where you left off, or start something new.", primary: "roadmap" as LinkKey, order: ["learn", "roadmap", "chat"] as LinkKey[] }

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

type TabKey = "activity" | "leaderboard" | "badges"

const TABS: { key: TabKey; label: string; icon: typeof Activity }[] = [
  { key: "activity", label: "Activity", icon: Activity },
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

  const [tab, setTab] = useState<TabKey>("activity")
  // Latched: a tab that has ever been opened stays fetch-enabled, so its panel
  // keeps its data when you switch away.
  const [opened, setOpened] = useState<TabKey[]>(["activity"])
  useEffect(() => {
    setOpened((prev) => (prev.includes(tab) ? prev : [...prev, tab]))
  }, [tab])

  const ready = mounted && !!userId
  const feed = useLazySection<FeedItem[]>(socialService.feed, ready && opened.includes("activity"))
  const board = useLazySection<LeaderboardEntry[]>(socialService.leaderboard, ready && opened.includes("leaderboard"))
  const badges = useLazySection<Achievement[]>(progressService.getAchievements, ready && opened.includes("badges"))

  // Hydration-mismatch guard (React #418): user.goal is only known after mount
  // (localStorage), so the server/first-paint render must use the same
  // DEFAULT_GOAL the server would, not branch on `user` before it's gated.
  const cfg = (mounted && user?.goal && GOAL_CONFIG[user.goal]) || DEFAULT_GOAL
  const primary = LINKS[cfg.primary]
  const PrimaryIcon = primary.icon
  // Everything in cfg.order except the primary — same destination set as the old
  // three quick-link cards, as chips instead of full-size surfaces.
  const secondary = useMemo(() => cfg.order.filter((k) => k !== cfg.primary), [cfg])

  return (
    <div className="space-y-8">
      {/* S3-1: Lucy leads the page — the Mentor Dashboard opens with her greeting and
          today's plan (the owner's Dashboard Test: this alone answers "what do I do
          today"). The old name-greeting folded into her hero line. */}
      <LucyPresence surface="dashboard" hero />

      {coreError && <ErrorNotice message={coreError} onRetry={() => setCoreReload((k) => k + 1)} />}

      <InstallPromptBanner />

      {/* S3-2/3/4: the week narrated from evidence, technology readiness (D-4), and
          the deterministic weekly digest. Each card is honestly absent without data. */}
      <LucyMentorHome />

      {/* S4-1: a recent slice of the mentor timeline (full history lives on /progress). */}
      <LucyTimeline recent={3} />

      {/* Primary action — the one thing this page wants you to do */}
      <section
        className="relative overflow-hidden rounded-2xl border border-primary/20 bg-gradient-to-br from-[#18221d] to-[#0f2d22] p-5 sm:p-6 md:p-8 shadow-xl animate-rise"
        style={{ animationDelay: "60ms" }}
      >
        <div className="absolute -right-10 -top-10 w-48 h-48 bg-primary/10 rounded-full blur-3xl pointer-events-none" />
        <div className="relative z-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-5 sm:gap-6">
          <div className="space-y-2 min-w-0">
            <span className="inline-block text-xs uppercase tracking-wider font-extrabold px-2.5 py-1 rounded bg-primary/15 text-primary border border-primary/10">
              {cfg.tag}
            </span>
            <h2 className="text-lg sm:text-xl font-bold text-on-surface mt-2">{primary.label}</h2>
            <p className="text-sm text-on-surface-variant max-w-md">{primary.desc}</p>
          </div>
          <button
            onClick={() => router.push(primary.href)}
            className="w-full sm:w-auto shrink-0 inline-flex items-center justify-center gap-2 bg-primary text-[#04261b] font-bold px-6 py-3.5 rounded-xl shadow-[0_4px_20px_rgba(16,224,160,0.35)] hover:opacity-90 active:scale-95 transition-all text-sm whitespace-nowrap"
          >
            <PrimaryIcon className="w-5 h-5" /> Start Learning <ArrowRight className="w-4 h-4" />
          </button>
        </div>

        {secondary.length > 0 && (
          <div className="relative z-10 flex flex-wrap gap-2 mt-6 pt-5 border-t border-[#3a4a40]/25">
            {secondary.map((key) => {
              const q = LINKS[key]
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
        )}
      </section>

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
          {lstate.resume.resume_reason === "all_caught_up" ? (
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
          ) : lstate.resume.current_lesson ? (
            <section
              className="rounded-xl border border-primary/30 bg-primary/5 p-5 animate-rise"
              style={{ animationDelay: "90ms" }}
            >
              <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-1.5">
                {lstate.resume.resume_reason === "continue_lesson" ? "Continue where you left off"
                  : lstate.resume.resume_reason === "next_in_path" ? "Up next in your path"
                  : lstate.resume.resume_reason === "next_path" ? "Start your next path"
                  : lstate.resume.resume_reason === "review_due" ? "Review is due"
                  : "Start your track"}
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
                  href={`/learn/lessons/${lstate.resume.current_lesson.lesson.id}`}
                  className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors shrink-0"
                >
                  Continue
                </Link>
              </div>
            </section>
          ) : null}
          <section
            className="grid grid-cols-2 sm:grid-cols-4 gap-px rounded-xl border border-[#3a4a40]/20 bg-[#3a4a40]/20 overflow-hidden animate-rise"
            style={{ animationDelay: "120ms" }}
          >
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
          {tab === "activity" && <ActivityPanel section={feed} />}
          {tab === "leaderboard" && <LeaderboardPanel section={board} onFindPeers={() => router.push("/messages")} />}
          {tab === "badges" && <BadgesPanel section={badges} onViewAll={() => router.push("/progress")} />}
        </div>
      </section>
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

function ActivityPanel({ section }: { section: Section<FeedItem[]> }) {
  return (
    <PanelShell section={section}>
      {(items) =>
        items.length === 0 ? (
          <EmptyState icon={Activity}>Follow peers to see their recent activity here.</EmptyState>
        ) : (
          <ul className="space-y-3">
            {items.slice(0, FEED_PREVIEW).map((item, idx) => (
              <li
                key={`${item.kind}-${item.lesson_id}-${item.user.id}-${idx}`}
                className="flex items-start gap-3 rounded-xl border border-[#3a4a40]/20 bg-[#18221d] p-4"
              >
                <div className="w-7 h-7 rounded-full bg-[#233029] flex items-center justify-center shrink-0">
                  {item.kind === "challenge_passed" ? (
                    <Code2 className="w-3.5 h-3.5 text-amber-400" />
                  ) : (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                  )}
                </div>
                <div className="min-w-0 flex-1 text-sm">
                  <span className="font-bold text-on-surface">{item.user.full_name}</span>{" "}
                  <span className="text-on-surface-variant">
                    {item.kind === "challenge_passed" ? "passed the challenge for" : "completed"}
                  </span>{" "}
                  <span className="text-on-surface">{item.lesson_title}</span>
                </div>
                {/* The feed always carried `at` but never showed it; on a wide row
                    it both anchors the right edge and answers "when". */}
                <span className="shrink-0 text-xs text-on-surface-variant tabular-nums">
                  {timeAgo(item.at)}
                </span>
              </li>
            ))}
          </ul>
        )
      }
    </PanelShell>
  )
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
