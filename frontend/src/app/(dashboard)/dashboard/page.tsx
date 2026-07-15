/*
 * Praxis924 — learner dashboard (greeting + stats + achievements + peer leaderboard).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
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
  Lock,
  Star,
  Activity,
  Code2,
  AlertTriangle,
  RotateCw,
} from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { contentService } from "../../../services/content-service"
import { progressService, ProgressSummary, Achievement } from "../../../services/progress-service"
import { socialService, PublicUser, FeedItem } from "../../../services/social-service"
import type { Technology } from "../../../services/admin-service"
import { extractError } from "../../../services/admin-service"
import { InstallPromptBanner } from "../../../components/install-prompt-banner"

function StatCard({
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
    <div
      className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 sm:p-5 hover:border-[#3a4a40]/40 transition-all"
      title={hint}
    >
      <div className="flex items-center gap-2 text-[10px] uppercase tracking-wider text-on-surface-variant font-semibold">
        {icon} <span className="truncate">{label}</span>
      </div>
      <div className={`text-2xl sm:text-3xl font-extrabold mt-2 ${colorClass}`}>{value}</div>
    </div>
  )
}

function CardSkeleton({ className = "" }: { className?: string }) {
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

interface LeaderboardEntry {
  user: PublicUser
  progress: {
    completion_pct: number
    lessons_completed: number
    lessons_total: number
    streak_days: number
  }
}

export default function DashboardPage() {
  const router = useRouter()
  const user = useAuthStore((s) => s.user)
  const [techs, setTechs] = useState<Technology[]>([])
  const [techsTotal, setTechsTotal] = useState(0)
  const [summary, setSummary] = useState<ProgressSummary | null>(null)
  const [achievements, setAchievements] = useState<Achievement[]>([])
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([])
  const [feed, setFeed] = useState<FeedItem[]>([])

  const [coreLoading, setCoreLoading] = useState(true)
  const [coreError, setCoreError] = useState<string | null>(null)
  const [socialLoading, setSocialLoading] = useState(true)
  const [socialError, setSocialError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  // `user` is read from localStorage synchronously, so the greeting differs
  // between the server render (guest) and the client's first paint (real user),
  // which React rejects as a hydration mismatch (#418). Gate the name behind a
  // mounted flag so both first renders match, then fill it in after mount.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  useEffect(() => {
    if (!user) return
    let cancelled = false

    const loadCore = async (): Promise<ProgressSummary | null> => {
      setCoreLoading(true)
      setCoreError(null)
      try {
        const [techList, progressSummary] = await Promise.all([
          contentService.listTechnologies(),
          progressService.summary(),
        ])
        if (cancelled) return null
        setTechs(techList.slice(0, 4))
        setTechsTotal(techList.length)
        setSummary(progressSummary)
        return progressSummary
      } catch (e) {
        if (!cancelled) setCoreError(extractError(e, "Failed to load your progress"))
        return null
      } finally {
        if (!cancelled) setCoreLoading(false)
      }
    }

    const loadSocial = async (progressSummary: ProgressSummary) => {
      setSocialLoading(true)
      setSocialError(null)
      try {
        const [userAchievements, followingList, feedItems] = await Promise.all([
          progressService.getAchievements(),
          socialService.listFollowing(user.id).catch(() => [] as PublicUser[]),
          socialService.feed().catch(() => [] as FeedItem[]),
        ])
        if (cancelled) return
        setAchievements(userAchievements)
        setFeed(feedItems)

        // Load friend progress summaries for relative leaderboard
        const friendProgressPromises = followingList.map(async (friend) => {
          try {
            const p = await socialService.getProgress(friend.id)
            return {
              user: friend,
              progress: {
                completion_pct: p.overall.completion_pct,
                lessons_completed: p.overall.lessons_completed,
                lessons_total: p.overall.lessons_total,
                streak_days: p.overall.streak_days,
              },
            }
          } catch {
            return null
          }
        })

        const resolvedFriends = (await Promise.all(friendProgressPromises)).filter(
          (item): item is LeaderboardEntry => item !== null
        )

        // Build sorted leaderboard (User + Friends)
        const sortedLeaderboard: LeaderboardEntry[] = [
          {
            user: {
              id: user.id,
              full_name: `${user.full_name} (You)`,
              avatar_url: user.avatar_url,
              target_role: user.target_role,
              is_following: false,
            },
            progress: {
              completion_pct: progressSummary.completion_pct,
              lessons_completed: progressSummary.lessons_completed,
              lessons_total: progressSummary.lessons_total,
              streak_days: progressSummary.streak_days,
            },
          },
          ...resolvedFriends,
        ].sort((a, b) => b.progress.completion_pct - a.progress.completion_pct)

        if (!cancelled) setLeaderboard(sortedLeaderboard)
      } catch (e) {
        if (!cancelled) setSocialError(extractError(e, "Failed to load achievements & social data"))
      } finally {
        if (!cancelled) setSocialLoading(false)
      }
    }

    loadCore().then((progressSummary) => {
      if (progressSummary) loadSocial(progressSummary)
      else {
        setSocialLoading(false)
        setSocialError("Couldn't load this — fix the progress error above and retry.")
      }
    })

    return () => {
      cancelled = true
    }
  }, [user, reloadKey])

  const retry = () => setReloadKey((k) => k + 1)

  const firstName = mounted ? ((user?.full_name || "").split(" ")[0] || "there") : "there"
  // Same hydration-mismatch guard as firstName above: user.goal is only known
  // after mount (localStorage), so the server/first-paint render must use the
  // same DEFAULT_GOAL the server would, not branch on `user` before it's gated.
  const cfg = (mounted && user?.goal && GOAL_CONFIG[user.goal]) || DEFAULT_GOAL
  const primary = LINKS[cfg.primary]
  const PrimaryIcon = primary.icon
  const unlockedCount = achievements.filter((a) => a.unlocked).length

  return (
    <div className="space-y-6 sm:space-y-8">
      {/* Greeting */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-on-surface tracking-tight truncate">
            Welcome back, {firstName}
          </h1>
          <p className="text-on-surface-variant text-sm mt-1">{cfg.line}</p>
        </div>
      </div>

      {coreError && <ErrorNotice message={coreError} onRetry={retry} />}

      <InstallPromptBanner />

      {/* Goal-aware hero CTA */}
      <div className="relative overflow-hidden rounded-2xl border border-primary/20 bg-gradient-to-br from-[#18221d] to-[#0f2d22] p-5 sm:p-6 md:p-8 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-5 sm:gap-6 shadow-xl">
        <div className="absolute -right-10 -top-10 w-48 h-48 bg-primary/10 rounded-full blur-3xl pointer-events-none" />
        <div className="relative z-10 space-y-2 min-w-0">
          <span className="inline-block text-[9px] uppercase tracking-wider font-extrabold px-2.5 py-1 rounded bg-primary/15 text-primary border border-primary/10">
            {cfg.tag}
          </span>
          <h2 className="text-lg sm:text-xl font-bold text-on-surface mt-2">{primary.label}</h2>
          <p className="text-sm text-on-surface-variant max-w-md">{primary.desc}</p>
        </div>
        <button
          onClick={() => router.push(primary.href)}
          className="relative z-10 w-full sm:w-auto shrink-0 inline-flex items-center justify-center gap-2 bg-primary text-[#04261b] font-bold px-6 py-3.5 rounded-xl shadow-[0_4px_20px_rgba(16,224,160,0.35)] hover:opacity-90 active:scale-95 transition-all text-sm whitespace-nowrap"
        >
          <PrimaryIcon className="w-5 h-5" /> Start Learning <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Stats and Layout columns */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left 2 Columns: Stats, Achievements, Techs */}
        <div className="lg:col-span-2 space-y-6 sm:space-y-8">
          {/* Real progress stats */}
          {coreLoading ? (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <CardSkeleton key={i} className="h-[84px]" />
              ))}
            </div>
          ) : (
            summary && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <StatCard
                  icon={<CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />}
                  label="Lessons Done"
                  value={`${summary.lessons_completed}/${summary.lessons_total}`}
                  colorClass="text-emerald-400"
                />
                <StatCard
                  icon={<BookOpen className="w-4 h-4 text-primary shrink-0" />}
                  label="Completion"
                  value={`${summary.completion_pct}%`}
                  colorClass="text-primary"
                />
                <StatCard
                  icon={<Target className="w-4 h-4 text-amber-400 shrink-0" />}
                  label="Accuracy"
                  value={summary.exercises_attempted ? `${summary.accuracy_pct}%` : "—"}
                  colorClass="text-amber-400"
                  hint={summary.exercises_attempted ? undefined : "Complete an exercise to see your accuracy"}
                />
                <StatCard
                  icon={<Flame className="w-4 h-4 text-orange-400 shrink-0" />}
                  label="Day Streak"
                  value={`${summary.streak_days}`}
                  colorClass="text-orange-400"
                />
              </div>
            )
          )}

          {/* Quick links to features */}
          <div className="grid gap-4 sm:grid-cols-3">
            {cfg.order.map((key) => {
              const q = LINKS[key]
              const Icon = q.icon
              return (
                <button
                  key={q.href}
                  onClick={() => router.push(q.href)}
                  className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
                >
                  <div className="flex items-center justify-between">
                    <div className="p-2 rounded-lg bg-[#233029] text-primary group-hover:bg-[#115e4a] group-hover:text-[#5eead4] transition-colors">
                      <Icon className="w-5 h-5" />
                    </div>
                    <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
                  </div>
                  <h3 className="font-bold text-on-surface mt-4">{q.label}</h3>
                  <p className="text-xs text-on-surface-variant mt-1">{q.desc}</p>
                </button>
              )
            })}
          </div>

          {/* Technologies */}
          <div>
            <div className="flex items-center justify-between mb-4 gap-2">
              <h2 className="text-lg font-bold text-on-surface flex items-center gap-2 min-w-0 truncate">
                <span>Learning Library</span>
              </h2>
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
              <div className="grid gap-4 sm:grid-cols-2">
                <CardSkeleton className="h-[92px]" />
                <CardSkeleton className="h-[92px]" />
              </div>
            ) : techs.length === 0 ? (
              <div className="text-center py-12 bg-[#18221d]/50 rounded-2xl border border-[#3a4a40]/20 text-on-surface-variant">
                <Boxes className="w-10 h-10 mx-auto mb-3 opacity-50" />
                No learning content is available yet.
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {techs.map((t) => (
                  <button
                    key={t.id}
                    onClick={() => router.push(`/learn/technologies/${t.slug}`)}
                    className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="font-bold text-on-surface truncate">{t.name}</h3>
                      <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors shrink-0" />
                    </div>
                    <p className="text-xs text-on-surface-variant mt-2 line-clamp-2">{t.description || "Explore learning roadmaps and paths"}</p>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Achievements & Friends Leaderboard */}
        <div className="space-y-6">
          {socialError && <ErrorNotice message={socialError} onRetry={retry} />}

          {/* Achievements Summary */}
          {socialLoading ? (
            <CardSkeleton className="h-[220px]" />
          ) : (
            achievements.length > 0 && (
              <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-on-surface flex items-center gap-2">
                    <Trophy className="w-4 h-4 text-amber-400" />
                    <span>Achievements</span>
                  </h3>
                  <span className="text-xs font-bold text-on-surface-variant px-2 py-0.5 rounded bg-[#233029]">
                    {unlockedCount}/{achievements.length}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {achievements.slice(0, 4).map((a) => (
                    <div
                      key={a.key}
                      className={`p-3 rounded-lg border text-center transition-all ${
                        a.unlocked
                          ? "border-primary/20 bg-primary/5 text-primary"
                          : "border-[#3a4a40]/10 bg-[#0f1714]/40 opacity-50"
                      }`}
                    >
                      <div className="w-8 h-8 mx-auto rounded-full bg-[#233029] flex items-center justify-center mb-1 text-xs">
                        {a.unlocked ? <Star className="w-4 h-4 fill-primary text-primary" /> : <Lock className="w-3.5 h-3.5 text-slate-500" />}
                      </div>
                      <div className="text-[10px] font-bold truncate text-on-surface">{a.label}</div>
                    </div>
                  ))}
                </div>
                <button
                  onClick={() => router.push("/progress")}
                  className="w-full text-center text-xs font-bold text-primary hover:underline flex items-center justify-center gap-1 mt-2"
                >
                  View all achievements <ArrowRight className="w-3 h-3" />
                </button>
              </div>
            )
          )}

          {/* Peer Leaderboard */}
          {socialLoading ? (
            <CardSkeleton className="h-[220px]" />
          ) : (
            <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-bold text-on-surface flex items-center gap-2 min-w-0 truncate">
                  <Users2 className="w-4 h-4 text-primary shrink-0" />
                  <span>Leaderboard</span>
                </h3>
                <button
                  onClick={() => router.push("/people")}
                  className="shrink-0 text-[10px] uppercase tracking-wider font-extrabold text-primary hover:underline flex items-center gap-0.5 whitespace-nowrap"
                >
                  <UserPlus className="w-3 h-3" /> Find Peers
                </button>
              </div>

              {leaderboard.length <= 1 ? (
                <div className="text-center py-6 px-4 bg-[#0f1714]/40 rounded-lg border border-[#3a4a40]/10">
                  <Users2 className="w-8 h-8 mx-auto mb-2 text-on-surface-variant opacity-40" />
                  <p className="text-xs text-on-surface-variant">You aren&apos;t following anyone yet.</p>
                  <button
                    onClick={() => router.push("/people")}
                    className="mt-3 inline-flex items-center gap-1.5 bg-primary/10 border border-primary/20 text-primary hover:bg-primary/20 font-bold px-3 py-1.5 rounded-lg text-[10px] transition-colors"
                  >
                    <UserPlus className="w-3 h-3" /> Follow Friends
                  </button>
                </div>
              ) : (
                <div className="space-y-3">
                  {leaderboard.map((entry, idx) => {
                    const isSelf = entry.user.id === user?.id
                    return (
                      <div
                        key={entry.user.id}
                        className={`flex items-center justify-between gap-2 p-3 rounded-lg border transition-all ${
                          isSelf ? "border-primary/30 bg-primary/5" : "border-[#3a4a40]/10 bg-[#0f1714]/30"
                        }`}
                      >
                        <div className="flex items-center gap-3 min-w-0">
                          <span className="text-xs font-bold text-on-surface-variant w-4 shrink-0">{idx + 1}</span>
                          {entry.user.avatar_url ? (
                            // eslint-disable-next-line @next/next/no-img-element
                            <img
                              src={entry.user.avatar_url}
                              alt={entry.user.full_name}
                              className="w-8 h-8 rounded-full border border-primary/15 object-cover shrink-0"
                            />
                          ) : (
                            <div className="w-8 h-8 rounded-full bg-[#233029] border border-[#3a4a40]/20 flex items-center justify-center text-xs font-bold text-primary shrink-0">
                              {entry.user.full_name.charAt(0)}
                            </div>
                          )}
                          <div className="min-w-0">
                            <div className="text-xs font-bold text-on-surface truncate">{entry.user.full_name}</div>
                            <div className="text-[10px] text-on-surface-variant truncate">
                              {entry.progress.lessons_completed} lessons done
                            </div>
                          </div>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="text-xs font-bold text-primary">{entry.progress.completion_pct}%</div>
                          {entry.progress.streak_days > 0 && (
                            <div className="text-[9px] text-orange-400 flex items-center gap-0.5 justify-end">
                              <Flame className="w-2.5 h-2.5 fill-orange-400" />
                              {entry.progress.streak_days}
                            </div>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )}

          {/* Followed-peers activity feed */}
          {socialLoading ? (
            <CardSkeleton className="h-[160px]" />
          ) : (
            <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 space-y-4">
              <h3 className="font-bold text-on-surface flex items-center gap-2">
                <Activity className="w-4 h-4 text-primary" />
                <span>Activity</span>
              </h3>
              {feed.length === 0 ? (
                <div className="text-center py-6 px-4 bg-[#0f1714]/40 rounded-lg border border-[#3a4a40]/10">
                  <Activity className="w-8 h-8 mx-auto mb-2 text-on-surface-variant opacity-40" />
                  <p className="text-xs text-on-surface-variant">
                    {leaderboard.length <= 1
                      ? "Follow peers to see their recent activity here."
                      : "No recent activity from people you follow yet."}
                  </p>
                </div>
              ) : (
                <ul className="space-y-3">
                  {feed.slice(0, 6).map((item, idx) => (
                    <li key={`${item.kind}-${item.lesson_id}-${item.user.id}-${idx}`} className="flex items-start gap-2.5">
                      <div className="w-7 h-7 rounded-full bg-[#233029] flex items-center justify-center shrink-0 mt-0.5">
                        {item.kind === "challenge_passed" ? (
                          <Code2 className="w-3.5 h-3.5 text-amber-400" />
                        ) : (
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                        )}
                      </div>
                      <div className="min-w-0 text-xs">
                        <span className="font-bold text-on-surface">{item.user.full_name}</span>{" "}
                        <span className="text-on-surface-variant">
                          {item.kind === "challenge_passed" ? "passed the challenge for" : "completed"}
                        </span>{" "}
                        <span className="text-on-surface">{item.lesson_title}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
