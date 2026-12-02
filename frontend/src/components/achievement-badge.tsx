/*
 * Praxis924 — achievement badge grid (shared by the self progress page and
 * public learner profiles). Icon keys come from the backend catalog
 * (backend/app/services/achievement_catalog.py) — keep this map in sync.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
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

/**
 * `width` describes the container this grid sits in, because Tailwind 3 has no
 * container queries here — `lg:` keys off the viewport, not the parent, so a
 * grid that widens on big screens would still be crammed inside a narrow rail.
 * Callers therefore declare their own context:
 *   "narrow" — a sidebar/rail column (the /progress achievements rail)
 *   "wide"   — a full-bleed card or panel
 */
export function AchievementGrid({
  achievements,
  width = "narrow",
}: {
  achievements: AchievementLike[]
  width?: "narrow" | "wide"
}) {
  const unlockedCount = achievements.filter((a) => a.unlocked).length
  const cols = width === "wide" ? "grid-cols-2 sm:grid-cols-3 lg:grid-cols-4" : "grid-cols-2"
  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-bold text-on-surface">Achievements</h2>
        <span className="text-xs font-bold text-on-surface-variant">{unlockedCount}/{achievements.length}</span>
      </div>
      <div className={`grid ${cols} gap-3`}>
        {achievements.map((a, i) => {
          const Icon = ACHIEVEMENT_ICONS[a.icon] || Star
          return (
            <div
              key={a.key}
              // Stagger is capped: uncapped, a full catalog trails ~50ms per badge
              // on top of the 0.5s rise, so the last tile lands about a second
              // late — and it replays every time this remounts in a tab panel.
              style={{ animationDelay: `${Math.min(i, 5) * 40}ms` }}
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
