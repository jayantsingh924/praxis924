/*
 * Praxis924 — learner progress (gamified: level/XP, ring, streak, achievements).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import {
  Loader2, CheckCircle2, Target, Flame, CalendarDays, BookOpen,
  Trophy, ArrowRight,
} from "lucide-react"
import { progressService, ProgressSummary, Achievement, ReviewItem } from "@/domains/learning/api/progress-service"
import { learnerService, LearnerState } from "@/domains/learning/api/learner-service"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { GuestWall } from "@/domains/identity/components/guest-wall"
import { AchievementGrid } from "@/domains/learning/components/achievement-badge"
import { LucyNarrative, LucyReadinessCard, useMentorHome } from "@/domains/mentor/components/lucy-mentor-home"
import { LucyCompactCard } from "@/domains/mentor/components/lucy-compact-card"
import { LucyTimeline } from "@/domains/mentor/components/lucy-timeline"
import { useT } from "@/shared/lib/i18n"


export default function ProgressPage() {
  const router = useRouter()
  const user = useAuthStore((s) => s.user)
  const token = useAuthStore((s) => s.token)
  const t = useT()
  const [summary, setSummary] = useState<ProgressSummary | null>(null)
  const [lstate, setLstate] = useState<LearnerState | null>(null)
  const [achievements, setAchievements] = useState<Achievement[]>([])
  const [reviewQueue, setReviewQueue] = useState<ReviewItem[]>([])
  const [loading, setLoading] = useState(true)

  // useAuthStore reads localStorage synchronously at store-creation time, so the
  // server (no window/localStorage) renders the GuestWall branch below, while the
  // client's very first paint already knows the real token and renders the real
  // page — a hydration mismatch (React #418). `mounted` is false on BOTH the
  // server render and the client's first hydration pass, so both sides emit the
  // same spinner; the real UI arrives a moment later as an ordinary
  // post-hydration update. Same pattern and same reason as (dashboard)/layout.tsx.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])
  const mentorHome = useMentorHome()   // silent-absent; renders nothing for guests

  useEffect(() => {
    if (!token) {            // guest — GuestWall renders below, no fetch
      setLoading(false)
      return
    }
    Promise.all([progressService.summary(), progressService.getAchievements(), learnerService.getState()])
      .then(([s, a, ls]) => {
        setSummary(s)
        setAchievements(a)
        setLstate(ls)
      })
      .catch(() => {})
      .finally(() => setLoading(false))
    // Audit G1 (owner ruling 2026-08-04): due reviews from OTHER tracks surface here,
    // labeled — the journey act only shows in-track reviews (JA 2.0.2), and without
    // this line an old track's earned review schedule would be visible nowhere.
    // Silent-absent on failure: reviews are a nicety on this page, never a blocker.
    progressService.getReviewQueue()
      .then(setReviewQueue)
      .catch(() => {})
  }, [token])

  // Must precede the token branch: this is the render the server and the client's
  // first pass agree on.
  if (!mounted) {
    return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  }

  if (!token) {
    return (
      <GuestWall
        icon={<Trophy className="w-7 h-7 text-primary" />}
        feature="Your Progress"
        description="Sign in to track lessons completed, exercise accuracy, daily streaks, and the achievement badges you unlock as you learn."
        bullets={[
          "Level up with XP earned from lessons and correct answers",
          "Keep a daily learning streak going",
          "Unlock achievement badges as you hit milestones",
          "See completion % and accuracy across your curriculum",
        ]}
      />
    )
  }

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  if (!summary) return <p className="text-on-surface-variant text-sm">Progress is unavailable right now.</p>

  const s = summary
  const noActivity = s.lessons_completed === 0 && s.exercises_attempted === 0

  // SERVER-owned XP/level (ADR 0021) — the client renders, never computes.
  const xp = lstate?.xp.xp ?? 0
  const lvl = {
    level: lstate?.xp.level ?? 1,
    title: lstate?.xp.title ?? "Newcomer",
    inLevel: lstate?.xp.in_level ?? 0,
    pct: lstate?.xp.level_pct ?? 0,
  }
  const XP_PER_LEVEL = lstate ? lstate.xp.next_level_at - (lstate.xp.xp - lstate.xp.in_level) : 300
  const firstName = (user?.full_name || "").split(" ")[0] || "Learner"

  // Motivational line — the one genuinely prose/motivational string on this
  // page, and Phase 4's first real slice: everything else here (labels,
  // "Progress", stat names) stays English in both languages per the
  // Hinglish-not-Hindi contract (see shared/lib/i18n.ts).
  const motivation = noActivity
    ? t("progress.motivation.noActivity")
    : s.streak_days >= 3
    ? t("progress.motivation.streak", { days: s.streak_days })
    : s.completion_pct >= 50
    ? t("progress.motivation.overHalfway")
    : t("progress.motivation.default")

  const ringPct = s.completion_pct
  const R = 54
  const C = 2 * Math.PI * R

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-on-surface">{firstName}'s Progress</h1>
        <p className="text-on-surface-variant text-sm mt-1">{motivation}</p>
      </div>

      {/* S4-2: the mentor's thread, framed as interpretation on this surface. */}
      <LucyCompactCard surface="progress" />

      {/* S3-2: the weekly narrative — since Sprint 2 (owner 2026-08-05) this page is its
          ONLY home (the dashboard copy was a duplicate; one surface, one voice). */}
      <LucyNarrative home={mentorHome} />

      {/* D-4 readiness — relocated here from the dashboard (Sprint 2 proposal #8):
          a measurement trend belongs on the surface that owns "how am I progressing
          over time". Renders nothing without a readiness row. */}
      <LucyReadinessCard home={mentorHome} />

      {/* S4-1: the visible history — recorded facts only, grouped by time. */}
      <LucyTimeline />

      {/* Audit G1 (owner ruling 2026-08-04): due reviews from OTHER tracks, labeled.
          The journey act only surfaces in-track reviews (JA 2.0.2); this is the one
          place an old track's earned review schedule stays visible — explicitly marked
          as belonging elsewhere, never silently mixed into the active track. */}
      {(() => {
        const activeTrack = (user?.learning_track || "").toLowerCase()
        const elsewhere = reviewQueue.filter(
          (r) => r.technology_slug && activeTrack && r.technology_slug.toLowerCase() !== activeTrack,
        )
        if (elsewhere.length === 0) return null
        const byTech = new Map<string, number>()
        for (const r of elsewhere) {
          const name = r.technology_name || r.technology_slug || "another track"
          byTech.set(name, (byTech.get(name) ?? 0) + 1)
        }
        return (
          <div className="rounded-xl bg-[#18221d] border border-[#3a4a40]/25 px-4 py-3 flex flex-wrap items-center gap-x-4 gap-y-1.5">
            <p className="text-xs text-on-surface-variant">
              <CalendarDays className="w-3.5 h-3.5 inline-block mr-1.5 align-[-2px] text-primary/70" />
              Reviews waiting outside your current track:
            </p>
            {Array.from(byTech.entries()).map(([name, count]) => (
              <span key={name} className="text-xs font-semibold text-on-surface">
                {name} <span className="text-on-surface-variant">— {count}</span>
              </span>
            ))}
          </div>
        )
      })()}

      {noActivity && (
        <div className="rounded-xl bg-[#18221d] border border-primary/20 p-5 flex items-center justify-between gap-4">
          <p className="text-sm text-on-surface-variant">No activity yet — complete a lesson or try exercises to start earning XP & badges.</p>
          <button onClick={() => router.push("/learn")} className="shrink-0 inline-flex items-center gap-1.5 text-xs font-bold px-4 py-2 rounded-lg bg-primary text-[#04261b] hover:opacity-90 transition-all active:scale-95">
            Start learning <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Dashboard grid: main metrics (left) + achievements rail (right) */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 items-start">
      <div className="xl:col-span-2 space-y-4">
      {/* Hero: completion ring + level/XP */}
      <div className="grid md:grid-cols-2 gap-4">
        {/* Completion ring */}
        <div className="relative overflow-hidden bg-gradient-to-br from-[#18221d] to-[#13201a] border border-[#3a4a40]/20 rounded-2xl p-6 flex items-center gap-6 animate-rise">
          <div className="absolute -right-8 -top-8 w-32 h-32 bg-primary/10 rounded-full blur-3xl" />
          <div className="relative shrink-0">
            <svg width="132" height="132" className="-rotate-90">
              <circle cx="66" cy="66" r={R} stroke="#233029" strokeWidth="10" fill="none" />
              <circle cx="66" cy="66" r={R} stroke="url(#g)" strokeWidth="10" fill="none" strokeLinecap="round"
                strokeDasharray={C} strokeDashoffset={C - (C * ringPct) / 100}
                style={{ transition: "stroke-dashoffset 1s cubic-bezier(0.16,1,0.3,1)" }} />
              <defs>
                <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#10e0a0" />
                  <stop offset="100%" stopColor="#5eead4" />
                </linearGradient>
              </defs>
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-3xl font-extrabold text-on-surface">{ringPct}%</span>
              <span className="text-[10px] uppercase tracking-wider text-on-surface-variant">complete</span>
            </div>
          </div>
          <div>
            <h2 className="text-sm font-bold text-on-surface flex items-center gap-2"><BookOpen className="w-4 h-4 text-primary" /> Lesson completion</h2>
            <p className="text-3xl font-bold text-on-surface mt-1">{s.lessons_completed}<span className="text-on-surface-variant text-lg">/{s.lessons_total}</span></p>
            {/* NOT "mastered" — contract D3: mastery is an evidence claim, never a
                completion count. This number is lessons whose quiz gate is earned. */}
            <p className="text-xs text-on-surface-variant mt-1">lessons with the quiz done</p>
          </div>
        </div>

        {/* Level / XP */}
        <div className="relative overflow-hidden bg-gradient-to-br from-[#18221d] to-[#13201a] border border-primary/20 rounded-2xl p-6 animate-rise" style={{ animationDelay: "80ms" }}>
          <div className="absolute -right-8 -top-8 w-32 h-32 bg-primary/15 rounded-full blur-3xl" />
          <div className="relative flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-14 h-14 rounded-2xl bg-primary/15 border border-primary/30 grid place-items-center text-primary animate-glow">
                <Trophy className="w-7 h-7" />
              </div>
              <div>
                <p className="text-[10px] uppercase tracking-wider text-on-surface-variant">Level {lvl.level}</p>
                <p className="text-xl font-extrabold bg-gradient-to-r from-[#10e0a0] to-[#5eead4] bg-clip-text text-transparent">{lvl.title}</p>
              </div>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold text-on-surface">{xp}</p>
              <p className="text-[10px] uppercase tracking-wider text-on-surface-variant">XP</p>
            </div>
          </div>
          <div className="relative mt-5">
            <div className="flex justify-between text-xs text-on-surface-variant mb-1.5">
              <span>Level {lvl.level}</span>
              <span>{lvl.inLevel}/{XP_PER_LEVEL} to Lv {lvl.level + 1}</span>
            </div>
            <div className="w-full bg-[#233029] h-2.5 rounded-full overflow-hidden">
              <div className="h-full bg-gradient-to-r from-[#10e0a0] to-[#5eead4] rounded-full shadow-[0_0_12px_rgba(16,224,160,0.4)] transition-all duration-700" style={{ width: `${lvl.pct}%` }} />
            </div>
            <p className="text-[11px] text-on-surface-variant mt-2">Earn XP: <span className="text-primary">+100</span>/lesson · <span className="text-primary">+25</span>/correct answer</p>
          </div>
        </div>
      </div>

      {/* Stat chips */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Stat icon={<Flame className="w-4 h-4" />} tint="orange" label="Day streak" value={`${s.streak_days}`} />
        <Stat icon={<Target className="w-4 h-4" />} tint="amber" label="Accuracy" value={s.exercises_attempted ? `${s.accuracy_pct}%` : "—"} />
        <Stat icon={<CalendarDays className="w-4 h-4" />} tint="sky" label="Active days" value={`${s.active_days}`} />
        <Stat icon={<CheckCircle2 className="w-4 h-4" />} tint="emerald" label="Lessons" value={`${s.lessons_completed}/${s.lessons_total}`} />
      </div>

      {/* Accuracy detail */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-sm font-bold text-on-surface flex items-center gap-2"><Target className="w-4 h-4 text-amber-300" /> Exercise accuracy</h2>
          <span className="text-sm font-bold text-on-surface">
            {s.exercises_attempted ? `${s.exercises_correct}/${s.exercises_attempted}` : "No attempts yet"}
          </span>
        </div>
        <div className="w-full bg-[#0f1714] h-2.5 rounded-full overflow-hidden">
          <div className="bg-gradient-to-r from-amber-400 to-amber-300 h-full rounded-full transition-all duration-700" style={{ width: `${s.accuracy_pct}%` }} />
        </div>
        <p className="text-xs text-on-surface-variant mt-2">
          {s.exercises_attempted
            ? `${s.accuracy_pct}% correct across ${s.exercises_attempted} attempt${s.exercises_attempted > 1 ? "s" : ""}.`
            : "Answer exercises in lessons to build your accuracy."}
        </p>
      </div>

      {/* Continue CTA */}
      {!noActivity && s.completion_pct < 100 && (
        <button onClick={async () => {
          // Canonical Resume decides where "Keep learning" goes (ADR 0021); /learn as fallback.
          try {
            const r = await learnerService.getResume()
            router.push(r.current_lesson ? `/learn/lessons/${r.current_lesson.lesson.id}` : "/learn")
          } catch { router.push("/learn") }
        }}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 bg-primary text-[#04261b] font-bold px-6 py-3 rounded-xl shadow-[0_4px_16px_rgba(16,224,160,0.3)] hover:opacity-90 active:scale-95 transition-all">
          Keep learning <ArrowRight className="w-4 h-4" />
        </button>
      )}
      </div>{/* /left column */}

      {/* Achievements rail */}
      <div className="xl:col-span-1">
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6 xl:sticky xl:top-20">
          <AchievementGrid achievements={achievements} />
        </div>
      </div>
      </div>{/* /dashboard grid */}
    </div>
  )
}

const TINTS: Record<string, string> = {
  orange: "text-orange-400 bg-orange-500/10",
  amber: "text-amber-300 bg-amber-500/10",
  sky: "text-sky-300 bg-sky-500/10",
  emerald: "text-emerald-300 bg-emerald-500/10",
}

function Stat({ icon, label, value, tint }: { icon: React.ReactNode; label: string; value: string; tint: string }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 lift hover:border-primary/25">
      <div className="flex items-center gap-2">
        <span className={`w-7 h-7 rounded-lg grid place-items-center ${TINTS[tint]}`}>{icon}</span>
        <span className="text-[10px] uppercase tracking-wider text-on-surface-variant">{label}</span>
      </div>
      <div className="text-2xl font-bold text-on-surface mt-2">{value}</div>
    </div>
  )
}
