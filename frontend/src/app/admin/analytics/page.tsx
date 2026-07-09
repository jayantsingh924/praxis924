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
  adminAnalyticsService, AnalyticsOverview, DayCount,
} from "../../../services/admin-analytics-service"
import { extractError } from "../../../services/admin-service"

// Chart mark color — validated against the dark surface (#18221d):
// lightness band, chroma and 3:1 contrast all pass. Hover uses the brand primary.
const BAR = "#0ea87a"
const BAR_HOVER = "#10e0a0"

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

      {/* Trends */}
      <div className="grid lg:grid-cols-2 gap-4">
        <TrendCard title="Signups — last 14 days" series={data.signups_by_day} />
        <TrendCard title="Exercise attempts — last 14 days" series={data.activity_by_day} />
      </div>

      {/* Top lessons + recent signups */}
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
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

        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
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

/** 14-day single-series bar chart. One hue, per-bar hover tooltip, 2px gaps,
 *  4px rounded top ends anchored to the baseline. */
function TrendCard({ title, series }: { title: string; series: DayCount[] }) {
  const max = Math.max(1, ...series.map((d) => d.count))
  const total = series.reduce((acc, d) => acc + d.count, 0)
  const fmt = (iso: string) =>
    new Date(iso + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" })

  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex items-baseline justify-between mb-4">
        <h3 className="text-sm font-bold text-on-surface">{title}</h3>
        <span className="text-xs text-on-surface-variant">{total} total</span>
      </div>
      <div className="flex items-end gap-[2px] h-28" role="img" aria-label={title}>
        {series.map((d) => (
          <div key={d.date} className="group relative flex-1 h-full flex flex-col justify-end">
            {/* hover target spans the full column height */}
            <div
              className="w-full rounded-t-[4px] transition-colors"
              style={{
                height: d.count > 0 ? `${Math.max(6, (d.count / max) * 100)}%` : "2px",
                backgroundColor: d.count > 0 ? BAR : "#26332c",
              }}
            />
            <div
              className="pointer-events-none absolute -top-8 left-1/2 -translate-x-1/2 hidden group-hover:block whitespace-nowrap bg-[#0a100d] border border-[#3a4a40]/40 rounded-md px-2 py-1 text-[11px] text-on-surface z-10"
            >
              {fmt(d.date)} · <span className="font-bold">{d.count}</span>
            </div>
            <div
              className="absolute inset-0"
              onMouseEnter={(e) => {
                const bar = (e.currentTarget.parentElement?.firstElementChild as HTMLElement)
                if (bar && d.count > 0) bar.style.backgroundColor = BAR_HOVER
              }}
              onMouseLeave={(e) => {
                const bar = (e.currentTarget.parentElement?.firstElementChild as HTMLElement)
                if (bar && d.count > 0) bar.style.backgroundColor = BAR
              }}
            />
          </div>
        ))}
      </div>
      <div className="flex justify-between mt-2 text-[10px] text-on-surface-variant">
        <span>{fmt(series[0]?.date || "")}</span>
        <span>{fmt(series[series.length - 1]?.date || "")}</span>
      </div>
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
            <span className="text-xs text-on-surface truncate">{item.label}</span>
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
