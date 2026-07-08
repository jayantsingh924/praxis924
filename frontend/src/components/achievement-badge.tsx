/*
 * Praxis924 — achievement badge grid (shared by the self progress page and
 * public learner profiles). Icon keys come from the backend catalog
 * (backend/app/services/achievement_catalog.py) — keep this map in sync.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { BookOpen, Zap, GraduationCap, Target, Crown, Flame, Rocket, Star, Users2, Lock } from "lucide-react"

const ACHIEVEMENT_ICONS: Record<string, typeof BookOpen> = {
  book: BookOpen,
  zap: Zap,
  graduation: GraduationCap,
  target: Target,
  crown: Crown,
  flame: Flame,
  rocket: Rocket,
  star: Star,
  users: Users2,
}

export interface AchievementLike {
  key: string
  label: string
  description: string
  icon: string
  unlocked: boolean
  unlocked_at?: string | null
}

export function AchievementGrid({ achievements }: { achievements: AchievementLike[] }) {
  const unlockedCount = achievements.filter((a) => a.unlocked).length
  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-bold text-on-surface">Achievements</h2>
        <span className="text-xs font-bold text-on-surface-variant">{unlockedCount}/{achievements.length}</span>
      </div>
      <div className="grid grid-cols-2 gap-3">
        {achievements.map((a, i) => {
          const Icon = ACHIEVEMENT_ICONS[a.icon] || Star
          return (
            <div
              key={a.key}
              style={{ animationDelay: `${i * 50}ms` }}
              className={`animate-rise relative rounded-xl border p-4 text-center transition-all ${
                a.unlocked ? "border-primary/30 bg-primary/5 lift" : "border-[#3a4a40]/20 bg-[#0f1714]/40 opacity-60"
              }`}
            >
              <div className={`w-11 h-11 mx-auto rounded-full grid place-items-center mb-2 ${a.unlocked ? "bg-primary/15 text-primary" : "bg-[#233029] text-slate-500"}`}>
                {a.unlocked ? <Icon className="w-5 h-5" /> : <Lock className="w-4 h-4" />}
              </div>
              <p className={`text-xs font-bold ${a.unlocked ? "text-on-surface" : "text-on-surface-variant"}`}>{a.label}</p>
              <p className="text-[10px] text-on-surface-variant mt-0.5 leading-tight">{a.description}</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
