/*
 * Praxis924 — admin: platform analytics dashboard.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * admin-analytics-dashboard-redesign (P1.2): five reasoning-ordered sections —
 * Platform Overview → Learner Activity → Learning Outcomes → User Growth →
 * Recent Activity — built entirely on the existing /overview, /trends,
 * recent-completions, and recent-attempts endpoints (P0 + P1.1). No new
 * backend code: the two preview fetches below just call the existing list
 * endpoints with `limit: 5` instead of their full page size.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import {
  Users, UserPlus, Activity, Target, BookOpenCheck, Boxes, Layers, FileCheck2,
  Loader2, ShieldCheck, TrendingUp, CheckCircle2,
} from "lucide-react"
import {
  adminAnalyticsService, AnalyticsOverview, TrendsResponse,
  RecentCompletionRow, RecentAttemptRow,
} from "@/domains/administration/api/admin-analytics-service"
import { extractError } from "@/shared/api/errors"
import { TrendChart } from "@/domains/administration/components/analytics/trend-chart"
import { RangeSelector, TrendRangeDays } from "@/domains/administration/components/analytics/range-selector"
import { PreviewCard } from "@/domains/administration/components/analytics/preview-card"
import { AttemptCard } from "@/domains/identity/components/admin/attempt-card"
import { parseUtc } from "@/shared/lib/date"

// Chart mark colour — one hue, and single-series charts only.
//
// Measured, not chosen: the palette validator run against this card surface (#18221d)
// rejects every pair of this product's brand hues for two-series use —
// mint↔teal is ΔE 8.2 to normal vision (hard fail, floor is 15) and mint↔sand is
// ΔE 5.7 under protanopia. So identity is never carried by colour here; each chart
// plots one measure and names it in its title, which is also why none needs a legend.
const BAR = "#0ea87a"

const PREVIEW_ROWS = 5

/** Short relative time — matches active-learners/page.tsx's own local helper. */
function timeAgo(iso: string): string {
  const seconds = Math.floor((Date.now() - parseUtc(iso).getTime()) / 1000)
  if (seconds < 60) return "just now"
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`
  return `${Math.floor(seconds / 86400)}d ago`
}

export default function AdminAnalyticsPage() {
  const [data, setData] = useState<AnalyticsOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // admin-analytics-recharts (P1.1): the four range-controlled trend charts are
  // fetched from a SEPARATE, lightweight endpoint so flipping the range selector
  // re-runs only these four queries, not the whole dashboard's headline computation.
  // ONE selector governs all three trend sections below (Learner Activity, Learning
  // Outcomes, User Growth) — they share this single fetch, never one per section.
  const [rangeDays, setRangeDays] = useState<TrendRangeDays>(30)
  const [trends, setTrends] = useState<TrendsResponse | null>(null)
  const [trendsLoading, setTrendsLoading] = useState(true)
  const [trendsError, setTrendsError] = useState<string | null>(null)

  // admin-analytics-dashboard-redesign (P1.2): Recent Activity previews — the
  // existing recent-completions/recent-attempts endpoints called at limit:5
  // instead of their full page size. No new backend code.
  const [previewCompletions, setPreviewCompletions] = useState<RecentCompletionRow[]>([])
  const [previewAttempts, setPreviewAttempts] = useState<RecentAttemptRow[]>([])
  const [previewLoading, setPreviewLoading] = useState(true)

  useEffect(() => {
    let active = true
    adminAnalyticsService
      .overview()
      .then((d) => { if (active) { setData(d); setError(null) } })
      .catch((err) => { if (active) setError(extractError(err, "Failed to load analytics")) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  useEffect(() => {
    let active = true
    setTrendsLoading(true)
    adminAnalyticsService
      .trends({ days: rangeDays })
      .then((d) => { if (active) { setTrends(d); setTrendsError(null) } })
      .catch((err) => { if (active) setTrendsError(extractError(err, "Failed to load trends")) })
      .finally(() => { if (active) setTrendsLoading(false) })
    return () => { active = false }
  }, [rangeDays])

  useEffect(() => {
    let active = true
    Promise.all([
      adminAnalyticsService.recentCompletions({ limit: PREVIEW_ROWS }),
      adminAnalyticsService.recentAttempts({ limit: PREVIEW_ROWS }),
    ])
      .then(([completions, attempts]) => {
        if (!active) return
        setPreviewCompletions(completions.items)
        setPreviewAttempts(attempts.items)
      })
      // Best-effort: a failed preview shouldn't block the rest of the dashboard —
      // PreviewCard's empty state covers a fetch failure the same as genuinely no data.
      .catch(() => {})
      .finally(() => { if (active) setPreviewLoading(false) })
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
    <div className="space-y-10">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Analytics</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Platform health at a glance — users, content and learning activity.
        </p>
      </div>

      {/* ── 1. Platform Overview — "how many learners are there, headline numbers" ── */}
      <section className="space-y-3">
        <SectionHeader title="Platform Overview" />
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <StatTile icon={<Users className="w-4 h-4" />} label="Total users" value={users.total} sub={`${users.admins} admins · ${users.learners} learners`} href="/admin/users" />
          <StatTile icon={<UserPlus className="w-4 h-4" />} label="New this week" value={users.new_7d} sub="signups, last 7 days" />
          <StatTile icon={<Activity className="w-4 h-4" />} label="Active learners" value={engagement.active_learners_7d} sub="learning activity, last 7 days" href="/admin/analytics/active-learners" />
          <StatTile icon={<Target className="w-4 h-4" />} label="Exercise accuracy" value={`${engagement.accuracy_pct}%`} sub={`${engagement.attempts} total attempts`} href="/admin/analytics/recent-attempts" />
        </div>
      </section>

      {/* ── 2. Learner Activity — "are they actually learning, over time" ── */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <SectionHeader title="Learner Activity" />
          {/* The ONE range selector governing every trend chart below (this section,
              Learning Outcomes, and User Growth) — they share a single /trends fetch. */}
          <RangeSelector value={rangeDays} onChange={setRangeDays} />
        </div>

        {trendsError && (
          <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">{trendsError}</div>
        )}

        {trendsLoading || !trends ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-6 h-6 text-primary animate-spin" />
          </div>
        ) : (
          <TrendChart
            title="Daily active learners"
            series={trends.active_learners_by_day}
            unit="learners"
            emptyLabel={`No active learners in the last ${rangeDays} days`}
          />
        )}
      </section>

      {/* ── 3. Learning Outcomes — "what's the outcome of that activity" ── */}
      {!trendsLoading && trends && (
        <section className="space-y-3">
          <SectionHeader title="Learning Outcomes" />
          <div className="grid lg:grid-cols-2 gap-4">
            <TrendChart
              title="Lesson completions"
              series={trends.completions_by_day}
              unit="completions"
              emptyLabel={`No completions in the last ${rangeDays} days`}
            />
            <TrendChart
              title="Exercise attempts"
              series={trends.attempts_by_day}
              unit="attempts"
              emptyLabel={`No exercise attempts in the last ${rangeDays} days`}
            />
          </div>
        </section>
      )}

      {/* ── 4. User Growth — "is the platform growing" ── */}
      {!trendsLoading && trends && (
        <section className="space-y-3">
          <SectionHeader title="User Growth" />
          <TrendChart
            title="Signups"
            series={trends.signups_by_day}
            unit="signups"
            emptyLabel={`No signups in the last ${rangeDays} days`}
          />
        </section>
      )}

      {/* Content — demoted, not deleted: legitimate data an admin may still want,
          but visually secondary to the four questions this redesign centers on. */}
      <section className="space-y-2">
        <h3 className="text-xs font-semibold text-on-surface-variant/70 uppercase tracking-wider">Content</h3>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-2">
          <ContentStat icon={<Boxes className="w-3.5 h-3.5" />} label="Technologies" value={content.technologies} sub={`${content.frameworks} learning paths`} />
          <ContentStat icon={<Layers className="w-3.5 h-3.5" />} label="Lessons" value={content.lessons} sub={`${content.generated} AI-generated`} />
          <ContentStat icon={<FileCheck2 className="w-3.5 h-3.5" />} label="Published" value={content.published} sub="live for learners" />
          <ContentStat icon={<BookOpenCheck className="w-3.5 h-3.5" />} label="Completions" value={engagement.completions} sub={`${engagement.completions_7d} in last 7d`} />
        </div>
      </section>

      {/* ── 5. Recent Activity — "where do I click to investigate right now" ── */}
      <section className="space-y-3">
        <SectionHeader title="Recent Activity" />
        <div className="grid lg:grid-cols-2 gap-4">
          <PreviewCard
            title="Recent completions"
            icon={<BookOpenCheck className="w-4 h-4" />}
            viewAllHref="/admin/analytics/recent-completions"
            isEmpty={!previewLoading && previewCompletions.length === 0}
            emptyLabel="No lesson completions yet."
          >
            {previewLoading ? (
              <div className="flex items-center justify-center py-6"><Loader2 className="w-5 h-5 text-primary animate-spin" /></div>
            ) : (
              <div className="divide-y divide-[#3a4a40]/10">
                {previewCompletions.map((c, i) => (
                  <Link
                    key={`${c.user_id}-${c.lesson_id}-${i}`}
                    href={`/admin/users/${c.user_id}`}
                    className="flex items-center gap-3 py-2.5 hover:bg-[#1d2a23] rounded-lg px-2 -mx-2 transition-colors"
                  >
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <div className="text-sm text-on-surface truncate">{c.full_name}</div>
                      <div className="text-xs text-on-surface-variant truncate">{c.lesson_title}</div>
                    </div>
                    <div className="text-[11px] text-on-surface-variant shrink-0">{timeAgo(c.completed_at)}</div>
                  </Link>
                ))}
              </div>
            )}
          </PreviewCard>

          <PreviewCard
            title="Recent attempts"
            icon={<Target className="w-4 h-4" />}
            viewAllHref="/admin/analytics/recent-attempts"
            isEmpty={!previewLoading && previewAttempts.length === 0}
            emptyLabel="No exercise attempts yet."
          >
            {previewLoading ? (
              <div className="flex items-center justify-center py-6"><Loader2 className="w-5 h-5 text-primary animate-spin" /></div>
            ) : (
              <div className="rounded-lg border border-[#3a4a40]/10 divide-y divide-[#3a4a40]/10 overflow-hidden -mx-1">
                {previewAttempts.map((a) => (
                  <AttemptCard key={a.attempt_id} attempt={a} learnerName={a.learner_name} learnerHref={`/admin/users/${a.learner_id}`} />
                ))}
              </div>
            )}
          </PreviewCard>

          <PreviewCard
            title="Latest signups"
            icon={<UserPlus className="w-4 h-4" />}
            viewAllHref="/admin/users"
            isEmpty={data.recent_users.length === 0}
            emptyLabel="No users yet."
          >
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
          </PreviewCard>

          <PreviewCard
            title="Most-completed lessons"
            icon={<TrendingUp className="w-4 h-4" />}
            // Already the complete top-5 by count — no fuller list exists to link to.
            isEmpty={data.top_lessons.length === 0}
            emptyLabel="No lesson completions yet."
          >
            <HBarList
              items={data.top_lessons.map((l) => ({ id: l.lesson_id, label: l.title, value: l.completions }))}
            />
          </PreviewCard>
        </div>
      </section>
    </div>
  )
}

function SectionHeader({ title }: { title: string }) {
  return <h2 className="text-sm font-bold text-on-surface-variant uppercase tracking-wider">{title}</h2>
}

function StatTile({
  icon, label, value, sub, href,
}: { icon: React.ReactNode; label: string; value: number | string; sub: string; href?: string }) {
  const body = (
    <>
      <div className="flex items-center gap-2 text-on-surface-variant text-xs">
        <span className="text-primary">{icon}</span> {label}
      </div>
      <div className="text-2xl font-bold text-on-surface mt-1.5">{value}</div>
      <div className="text-[11px] text-on-surface-variant mt-0.5">{sub}</div>
    </>
  )
  // admin-active-learners-drilldown: a KPI a drill-down actually exists for
  // becomes a link — hover/focus affordance so it reads as clickable, not
  // just decorated, matching admin/users/page.tsx's clickable-row pattern.
  if (href) {
    return (
      <Link
        href={href}
        className="block bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 hover:border-primary/40 hover:bg-[#1d2a23] transition-all cursor-pointer"
      >
        {body}
      </Link>
    )
  }
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      {body}
    </div>
  )
}

/** Compact stat pill for the demoted Content strip — smaller and quieter than
 * `StatTile`, on purpose (see design.md Decision 3: demoted, not deleted). */
function ContentStat({
  icon, label, value, sub,
}: { icon: React.ReactNode; label: string; value: number | string; sub: string }) {
  return (
    <div className="bg-[#18221d]/60 border border-[#3a4a40]/10 rounded-lg px-3 py-2">
      <div className="flex items-center gap-1.5 text-on-surface-variant text-[11px]">
        <span className="text-on-surface-variant">{icon}</span> {label}
      </div>
      <div className="text-base font-bold text-on-surface mt-0.5">{value}</div>
      <div className="text-[10px] text-on-surface-variant/70">{sub}</div>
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
