/*
 * Praxis924 — learner progress (gamified: level/XP, ring, streak, achievements).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import {
  Loader2, CheckCircle2, Target, Flame, CalendarDays, BookOpen,
  Trophy, Zap, Star, Crown, Rocket, Lock, Sparkles, GraduationCap, ArrowRight,
} from "lucide-react"
import { progressService, ProgressSummary } from "../../../services/progress-service"
import { useAuthStore } from "../../../store/use-auth-store"
import { GuestWall } from "../../../components/guest-wall"

const LEVEL_TITLES = ["Novice", "Explorer", "Apprentice", "Practitioner", "Specialist", "Expert", "Master", "Grandmaster"]
const XP_PER_LEVEL = 300

function levelInfo(xp: number) {
  const level = Math.floor(xp / XP_PER_LEVEL) + 1
  const inLevel = xp % XP_PER_LEVEL
  const title = LEVEL_TITLES[Math.min(level - 1, LEVEL_TITLES.length - 1)]
  return { level, inLevel, pct: Math.round((inLevel / XP_PER_LEVEL) * 100), title }
}

export default function ProgressPage() {
  const router = useRouter()
  const user = useAuthStore((s) => s.user)
  const token = useAuthStore((s) => s.token)
  const [summary, setSummary] = useState<ProgressSummary | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!token) {            // guest — GuestWall renders below, no fetch
      setLoading(false)
      return
    }
    progressService.summary().then(setSummary).catch(() => {}).finally(() => setLoading(false))
  }, [token])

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

  // Derived XP / level (purely from real activity).
  const xp = s.lessons_completed * 100 + s.exercises_correct * 25
  const lvl = levelInfo(xp)
  const firstName = (user?.full_name || "").split(" ")[0] || "Learner"

  // Achievement badges — all computed from real data.
  const badges = [
    { id: "first", label: "First Steps", desc: "Complete your first lesson", icon: BookOpen, unlocked: s.lessons_completed >= 1, color: "emerald" },
    { id: "five", label: "Warming Up", desc: "Complete 5 lessons", icon: Zap, unlocked: s.lessons_completed >= 5, color: "emerald" },
    { id: "ten", label: "Scholar", desc: "Complete 10 lessons", icon: GraduationCap, unlocked: s.lessons_completed >= 10, color: "sky" },
    { id: "half", label: "Halfway There", desc: "Reach 50% completion", icon: Target, unlocked: s.completion_pct >= 50, color: "sky" },
    { id: "all", label: "Champion", desc: "Complete every lesson", icon: Crown, unlocked: s.completion_pct >= 100, color: "amber" },
    { id: "streak3", label: "On Fire", desc: "3-day streak", icon: Flame, unlocked: s.streak_days >= 3, color: "orange" },
    { id: "streak7", label: "Unstoppable", desc: "7-day streak", icon: Rocket, unlocked: s.streak_days >= 7, color: "orange" },
    { id: "sharp", label: "Sharp Shooter", desc: "80%+ accuracy (5+ tries)", icon: Star, unlocked: s.accuracy_pct >= 80 && s.exercises_attempted >= 5, color: "amber" },
  ]
  const unlocked = badges.filter((b) => b.unlocked).length

  // Motivational line
  const motivation = noActivity
    ? "Your journey starts with a single lesson. Let's go!"
    : s.streak_days >= 3
    ? `🔥 ${s.streak_days}-day streak — keep the fire alive!`
    : s.completion_pct >= 50
    ? "Over halfway there. Outstanding work!"
    : "Every lesson is a step forward. Keep going!"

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
            <p className="text-xs text-on-surface-variant mt-1">lessons mastered</p>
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
        <button onClick={() => router.push("/roadmap")}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 bg-primary text-[#04261b] font-bold px-6 py-3 rounded-xl shadow-[0_4px_16px_rgba(16,224,160,0.3)] hover:opacity-90 active:scale-95 transition-all">
          Keep learning <ArrowRight className="w-4 h-4" />
        </button>
      )}
      </div>{/* /left column */}

      {/* Achievements rail */}
      <div className="xl:col-span-1">
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-6 xl:sticky xl:top-20">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-on-surface flex items-center gap-2"><Sparkles className="w-4 h-4 text-amber-300" /> Achievements</h2>
            <span className="text-xs font-bold text-on-surface-variant">{unlocked}/{badges.length}</span>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {badges.map((b, i) => {
              const Icon = b.icon
              return (
                <div key={b.id} style={{ animationDelay: `${i * 50}ms` }}
                  className={`animate-rise relative rounded-xl border p-4 text-center transition-all ${
                    b.unlocked ? "border-primary/30 bg-primary/5 lift" : "border-[#3a4a40]/20 bg-[#0f1714]/40 opacity-60"
                  }`}>
                  <div className={`w-11 h-11 mx-auto rounded-full grid place-items-center mb-2 ${b.unlocked ? "bg-primary/15 text-primary" : "bg-[#233029] text-slate-500"}`}>
                    {b.unlocked ? <Icon className="w-5 h-5" /> : <Lock className="w-4 h-4" />}
                  </div>
                  <p className={`text-xs font-bold ${b.unlocked ? "text-on-surface" : "text-on-surface-variant"}`}>{b.label}</p>
                  <p className="text-[10px] text-on-surface-variant mt-0.5 leading-tight">{b.desc}</p>
                </div>
              )
            })}
          </div>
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
