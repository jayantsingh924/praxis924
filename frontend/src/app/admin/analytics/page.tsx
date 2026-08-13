/*
 * Praxis924 — admin: platform analytics dashboard.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import {
  Users, UserPlus, Activity, Target, BookOpenCheck, Boxes, Layers, FileCheck2,
  Loader2, ShieldCheck, TrendingUp,
} from "lucide-react"
import {
  adminAnalyticsService, AnalyticsOverview,
} from "../../../services/admin-analytics-service"
import { extractError } from "../../../services/admin-service"
import { AreaChart } from "../_components/area-chart"

// Chart mark colour — one hue, and single-series charts only.
//
// Measured, not chosen: the palette validator run against this card surface (#18221d)
// rejects every pair of this product's brand hues for two-series use —
// mint↔teal is ΔE 8.2 to normal vision (hard fail, floor is 15) and mint↔sand is
// ΔE 5.7 under protanopia. So identity is never carried by colour here; each chart
// plots one measure and names it in its title, which is also why none needs a legend.
const BAR = "#0ea87a"

export default function AdminAnalyticsPage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    adminAnalyticsService
      .overview()
      .then((d) => { if (active) { setData(d); setError(null) } })
      .catch((err) => { if (active) setError(extractError(err, "Failed to load analytics")) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <Loader2 className="w-7 h-7 text-primary animate-spin" />
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">
        {error || "No analytics data"}
      </div>
    )
  }

  const { users, content, engagement } = data

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Analytics</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Platform health at a glance — users, content and learning activity.
        </p>
      </div>

      {/* Users & engagement headline */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatTile icon={<Users className="w-4 h-4" />} label="Total users" value={users.total} sub={`${users.admins} admins · ${users.learners} learners`} />
        <StatTile icon={<UserPlus className="w-4 h-4" />} label="New this week" value={users.new_7d} sub="signups, last 7 days" />
        <StatTile icon={<Activity className="w-4 h-4" />} label="Active learners" value={engagement.active_learners_7d} sub="practiced in last 7 days" />
        <StatTile icon={<Target className="w-4 h-4" />} label="Exercise accuracy" value={`${engagement.accuracy_pct}%`} sub={`${engagement.attempts} total attempts`} />
      </div>

      {/* Content headline */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatTile icon={<Boxes className="w-4 h-4" />} label="Technologies" value={content.technologies} sub={`${content.frameworks} learning paths`} />
        <StatTile icon={<Layers className="w-4 h-4" />} label="Lessons" value={content.lessons} sub={`${content.generated} AI-generated`} />
        <StatTile icon={<FileCheck2 className="w-4 h-4" />} label="Published" value={content.published} sub="live for learners" />
        <StatTile icon={<BookOpenCheck className="w-4 h-4" />} label="Completions" value={engagement.completions} sub={`${engagement.completions_7d} in last 7 days`} />
      </div>

      {/* Trends.
          Three single-series charts rather than two, and logins is the one that was
          missing: sessions are the densest signal the platform records, while the old
          pair charted attempts — which can sit at zero for weeks and made half this
          row look broken. Each chart plots ONE measure on ONE axis; signups (tens) and
          logins (hundreds) are different scales and must never share a y-axis. */}
      <div className="grid lg:grid-cols-3 gap-4">
        <AreaChart
          title="Logins per day"
          series={data.logins_by_day}
          unit="logins"
          emptyLabel="No logins in the last 30 days"
        />
        <AreaChart
          title="Signups per day"
          series={data.signups_by_day}
          unit="signups"
          emptyLabel="No signups in the last 30 days"
        />
        <AreaChart
          title="Exercise attempts per day"
          series={data.activity_by_day}
          unit="attempts"
          emptyLabel="No exercise attempts in the last 30 days"
        />
      </div>

      {/* Top lessons + recent signups */}
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="min-w-0 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-on-surface mb-4">
            <TrendingUp className="w-4 h-4 text-primary" /> Most-completed lessons
          </h3>
          {data.top_lessons.length === 0 ? (
            <p className="text-sm text-on-surface-variant py-6 text-center">No lesson completions yet.</p>
          ) : (
            <HBarList
              items={data.top_lessons.map((l) => ({ id: l.lesson_id, label: l.title, value: l.completions }))}
            />
          )}
        </div>

        <div className="min-w-0 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-on-surface mb-4">
            <UserPlus className="w-4 h-4 text-primary" /> Latest signups
          </h3>
          {data.recent_users.length === 0 ? (
            <p className="text-sm text-on-surface-variant py-6 text-center">No users yet.</p>
          ) : (
            <div className="divide-y divide-[#3a4a40]/10">
              {data.recent_users.map((u) => (
                <Link
                  key={u.id}
                  href={`/admin/users/${u.id}`}
                  className="flex items-center gap-3 py-2.5 hover:bg-[#1d2a23] rounded-lg px-2 -mx-2 transition-colors"
                >
                  <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                    {u.role === "admin"
                      ? <ShieldCheck className="w-4 h-4 text-primary" />
                      : <Users className="w-4 h-4 text-primary" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm text-on-surface truncate">{u.full_name}</div>
                    <div className="text-xs text-on-surface-variant truncate">{u.email}</div>
                  </div>
                  <div className="text-[11px] text-on-surface-variant shrink-0">
                    {new Date(u.created_at).toLocaleDateString()}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function StatTile({
  icon, label, value, sub,
}: { icon: React.ReactNode; label: string; value: number | string; sub: string }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center gap-2 text-on-surface-variant text-xs">
        <span className="text-primary">{icon}</span> {label}
      </div>
      <div className="text-2xl font-bold text-on-surface mt-1.5">{value}</div>
      <div className="text-[11px] text-on-surface-variant mt-0.5">{sub}</div>
    </div>
  )
}

/** Horizontal bar list with direct value labels (magnitude by category). */
function HBarList({ items }: { items: { id: string; label: string; value: number }[] }) {
  const max = Math.max(1, ...items.map((i) => i.value))
  return (
    <div className="space-y-3">
      {items.map((item) => (
        <div key={item.id} className="group">
          <div className="flex items-baseline justify-between gap-3 mb-1">
            {/* min-w-0 is what makes `truncate` actually truncate. Without it this flex
                item's min-content width is the full un-wrapped title (truncate sets
                `white-space: nowrap`), so a long lesson name pushed the card past the
                viewport — measured at 75px of horizontal document overflow on a 390px
                screen, and this page was the only admin page that overflowed. */}
            <span className="text-xs text-on-surface truncate min-w-0">{item.label}</span>
            <span className="text-xs font-bold text-on-surface shrink-0">{item.value}</span>
          </div>
          <div className="h-2 rounded-r-[4px] bg-[#0f1714] overflow-hidden">
            <div
              className="h-full rounded-r-[4px] transition-colors"
              style={{ width: `${(item.value / max) * 100}%`, backgroundColor: BAR }}
            />
          </div>
        </div>
      ))}
    </div>
  )
}
