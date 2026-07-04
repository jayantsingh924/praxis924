/*
 * Praxis924 — learner dashboard (real landing: greeting + live library + quick links).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { BookOpen, Map, GraduationCap, ChevronRight, Loader2, Boxes, CheckCircle2, Target, Flame, Swords, ArrowRight, Brain, CalendarClock } from "lucide-react"
import { useAuthStore } from "../../../store/use-auth-store"
import { contentService } from "../../../services/content-service"
import { progressService, ProgressSummary, ReviewItem } from "../../../services/progress-service"
import type { Technology } from "../../../services/admin-service"
import { extractError } from "../../../services/admin-service"

function StatCard({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-on-surface-variant">
        {icon} {label}
      </div>
      <div className="text-2xl font-bold text-on-surface mt-1.5">{value}</div>
    </div>
  )
}

const LINKS = {
  learn: { label: "Browse Lessons", desc: "Structured lessons, basics to advanced", href: "/learn", icon: BookOpen },
  roadmap: { label: "Your Roadmap", desc: "Your personalized week-by-week plan", href: "/roadmap", icon: Map },
  chat: { label: "AI Teacher", desc: "Ask questions and discuss concepts", href: "/chat", icon: GraduationCap },
  mock: { label: "Mock Interview", desc: "Simulate a real technical interview", href: "/mock-interview", icon: Swords },
} as const

type LinkKey = keyof typeof LINKS

// Per-goal dashboard tailoring: hero line + primary CTA + quick-link ordering.
const GOAL_CONFIG: Record<string, { tag: string; line: string; primary: LinkKey; order: LinkKey[] }> = {
  interview_prep: { tag: "Interview Prep", line: "Let's get you interview-ready.", primary: "mock", order: ["mock", "roadmap", "learn"] },
  skill_enhancement: { tag: "Skill Enhancement", line: "Time to deepen your mastery.", primary: "roadmap", order: ["roadmap", "learn", "chat"] },
  job_switch: { tag: "Tech Switch", line: "Let's ramp you into your new stack.", primary: "roadmap", order: ["roadmap", "learn", "chat"] },
  certification: { tag: "Certification", line: "Let's get you exam-ready.", primary: "roadmap", order: ["roadmap", "learn", "chat"] },
}
const DEFAULT_GOAL = { tag: "Learning", line: "Pick up where you left off, or start something new.", primary: "roadmap" as LinkKey, order: ["learn", "roadmap", "chat"] as LinkKey[] }

export default function DashboardPage() {
  const router = useRouter()
  const user = useAuthStore((s) => s.user)
  const [techs, setTechs] = useState<Technology[]>([])
  const [summary, setSummary] = useState<ProgressSummary | null>(null)
  const [reviewQueue, setReviewQueue] = useState<ReviewItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    contentService
      .listTechnologies()
      .then(setTechs)
      .catch((e) => setError(extractError(e, "Failed to load library")))
      .finally(() => setLoading(false))
    progressService.summary().then(setSummary).catch(() => {})
    progressService.getReviewQueue().then(setReviewQueue).catch(() => {})
  }, [])

  const firstName = (user?.full_name || "").split(" ")[0] || "there"
  const cfg = (user?.goal && GOAL_CONFIG[user.goal]) || DEFAULT_GOAL
  const primary = LINKS[cfg.primary]
  const PrimaryIcon = primary.icon

  return (
    <div className="space-y-8">
      {/* Greeting */}
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Welcome back, {firstName}</h1>
        <p className="text-on-surface-variant text-sm mt-1">{cfg.line}</p>
      </div>

      {/* Goal-aware hero CTA */}
      <div className="relative overflow-hidden rounded-2xl border border-primary/20 bg-gradient-to-br from-[#18221d] to-[#13201a] p-6 flex items-center justify-between gap-4">
        <div className="absolute -right-10 -top-10 w-40 h-40 bg-primary/10 rounded-full blur-3xl pointer-events-none" />
        <div className="relative z-10">
          <span className="inline-block text-[10px] uppercase tracking-wider font-bold px-2 py-1 rounded bg-primary/15 text-primary">{cfg.tag}</span>
          <h2 className="text-lg font-bold text-on-surface mt-2">{primary.label}</h2>
          <p className="text-sm text-on-surface-variant mt-0.5">{primary.desc}</p>
        </div>
        <button
          onClick={() => router.push(primary.href)}
          className="relative z-10 shrink-0 inline-flex items-center gap-2 bg-primary text-[#04261b] font-bold px-5 py-3 rounded-xl shadow-[0_4px_16px_rgba(16,224,160,0.3)] hover:opacity-90 active:scale-95 transition-all"
        >
          <PrimaryIcon className="w-5 h-5" /> Start <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Real progress stats */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <StatCard icon={<CheckCircle2 className="w-4 h-4 text-emerald-300" />} label="Lessons done"
            value={`${summary.lessons_completed}/${summary.lessons_total}`} />
          <StatCard icon={<BookOpen className="w-4 h-4 text-primary" />} label="Completion"
            value={`${summary.completion_pct}%`} />
          <StatCard icon={<Target className="w-4 h-4 text-amber-300" />} label="Exercise accuracy"
            value={summary.exercises_attempted ? `${summary.accuracy_pct}%` : "—"} />
          <StatCard icon={<Flame className="w-4 h-4 text-orange-400" />} label="Day streak"
            value={`${summary.streak_days}`} />
        </div>
      )}

      {/* Quick links to the real features (ordered by goal) */}
      <div className="grid gap-3 sm:grid-cols-3">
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
                <Icon className="w-6 h-6 text-primary" />
                <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
              </div>
              <h3 className="font-bold text-on-surface mt-3">{q.label}</h3>
              <p className="text-xs text-on-surface-variant mt-1">{q.desc}</p>
            </button>
          )
        })}
      </div>

      {/* Spaced-repetition review queue */}
      {reviewQueue.length > 0 && (
        <div className="rounded-2xl border border-amber-500/20 bg-amber-500/5 p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Brain className="w-5 h-5 text-amber-300" />
              <h2 className="font-bold text-on-surface">Due for Review</h2>
              <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300">
                {reviewQueue.length}
              </span>
            </div>
            <button
              onClick={() => router.push("/review")}
              className="text-xs text-amber-300 font-bold hover:underline flex items-center gap-1"
            >
              Start review <ArrowRight className="w-3 h-3" />
            </button>
          </div>
          <div className="space-y-1.5">
            {reviewQueue.slice(0, 3).map((item) => (
              <div key={item.lesson_id} className="flex items-center justify-between gap-2 text-sm">
                <span className="text-on-surface truncate">{item.lesson_title}</span>
                <span className="text-xs text-on-surface-variant shrink-0 flex items-center gap-1">
                  <CalendarClock className="w-3 h-3" />
                  {item.next_review_date}
                </span>
              </div>
            ))}
            {reviewQueue.length > 3 && (
              <p className="text-xs text-on-surface-variant mt-1">
                +{reviewQueue.length - 3} more…
              </p>
            )}
          </div>
        </div>
      )}

      {/* Live library */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-lg font-bold text-on-surface">Technologies</h2>
          {techs.length > 0 && (
            <button onClick={() => router.push("/learn")} className="text-xs text-primary font-bold hover:underline">
              View all
            </button>
          )}
        </div>

        {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
        ) : techs.length === 0 ? (
          <div className="text-center py-12 text-on-surface-variant">
            <Boxes className="w-10 h-10 mx-auto mb-3 opacity-50" />
            No learning content is available yet.
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {techs.map((t) => (
              <button
                key={t.id}
                onClick={() => router.push(`/learn/technologies/${t.slug}`)}
                className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
              >
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-on-surface">{t.name}</h3>
                  <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
                </div>
                <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">{t.description || "Explore lessons"}</p>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
