/*
 * Praxis924 — admin: platform dashboard.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import {
  Loader2, AlertTriangle, CheckCircle, Clock, FileText, BookOpen,
  Database, Zap, ShieldCheck, TrendingUp, RotateCcw, ChevronRight,
  RefreshCw, ExternalLink, AlertCircle, Circle, HelpCircle,
} from "lucide-react"
import { adminDashboardService, AdminDashboardSummary, GenerationQueue, ContentQuality, ContentCounts, GenerationRunOut, LessonReviewRunOut } from "../../../services/admin-dashboard-service"
import { extractError } from "../../../services/admin-service"

// `fill` is a real CSS colour for the inline `backgroundColor` on the queue progress
// bars. It exists because the bars were painted with `cfg.text.replace("text-", "")`,
// which yields "amber-300" — not a colour any browser understands, so the declaration
// was dropped and every bar rendered invisible even though its width was correct
// (the row still read "1 / 3 (33%)" beside an empty track). Tailwind class names
// cannot be string-sliced into CSS values; the hexes below are the same Tailwind
// 300-level steps those classes refer to.
const STATUS_COLORS = {
  queued: { bg: "bg-amber-500/10", text: "text-amber-300", border: "border-amber-500/20", fill: "#fcd34d", icon: Clock, label: "Queued" },
  generating: { bg: "bg-blue-500/10", text: "text-blue-300", border: "border-blue-500/20", fill: "#93c5fd", icon: RotateCcw, label: "Generating" },
  generated: { bg: "bg-emerald-500/10", text: "text-emerald-300", border: "border-emerald-500/20", fill: "#6ee7b7", icon: CheckCircle, label: "Completed" },
  failed: { bg: "bg-red-500/10", text: "text-red-300", border: "border-red-500/20", fill: "#fca5a5", icon: AlertCircle, label: "Failed" },
} as const

const REVIEW_STATUS_COLORS = {
  open: { bg: "bg-amber-500/10", text: "text-amber-300", border: "border-amber-500/20", icon: Clock, label: "Open" },
  acknowledged: { bg: "bg-emerald-500/10", text: "text-emerald-300", border: "border-emerald-500/20", icon: CheckCircle, label: "Acknowledged" },
  dismissed: { bg: "bg-slate-500/10", text: "text-slate-300", border: "border-slate-500/20", icon: ShieldCheck, label: "Dismissed" },
  failed: { bg: "bg-red-500/10", text: "text-red-300", border: "border-red-500/20", icon: AlertCircle, label: "Failed" },
} as const

function StatCard({ icon, label, value, sub, trend, trendUp = true }: {
  icon: React.ReactNode
  label: string
  value: number | string
  sub: string
  trend?: string
  trendUp?: boolean
}) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex items-center gap-2 text-on-surface-variant text-xs">
        <span className="text-primary">{icon}</span> {label}
      </div>
      <div className="flex items-baseline gap-2 mt-1.5">
        <span className="text-2xl font-bold text-on-surface">{value}</span>
        {trend && (
          <span className={`text-xs font-medium ${trendUp ? "text-emerald-300" : "text-red-300"}`}>
            {trend}
          </span>
        )}
      </div>
      <div className="text-[11px] text-on-surface-variant mt-0.5">{sub}</div>
    </div>
  )
}

function QueueStatusRow({ label, count, total, colorKey }: {
  label: string
  count: number
  total: number
  colorKey: keyof typeof STATUS_COLORS
}) {
  const cfg = STATUS_COLORS[colorKey]
  const Icon = cfg.icon
  const pct = total > 0 ? Math.round((count / total) * 100) : 0
  return (
    <div className="flex items-center gap-3">
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${cfg.bg} ${cfg.border}`}>
        <Icon className={`w-4 h-4 ${cfg.text}`} />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between text-sm">
          <span className="text-on-surface font-medium">{label}</span>
          <span className="text-on-surface-variant">{count} / {total} ({pct}%)</span>
        </div>
        <div className="h-1.5 bg-[#0f1714] rounded-full overflow-hidden mt-1">
          <div
            className="h-full rounded-full transition-all"
            // A 0% row still shows nothing, which is correct — but any non-zero count
            // now gets a visible fill, so the bar agrees with the number beside it.
            style={{ width: `${pct}%`, backgroundColor: cfg.fill }}
          />
        </div>
      </div>
    </div>
  )
}

function ReviewStatusRow({ label, count, colorKey }: {
  label: string
  count: number
  colorKey: keyof typeof REVIEW_STATUS_COLORS
}) {
  const cfg = REVIEW_STATUS_COLORS[colorKey]
  const Icon = cfg.icon
  return (
    <div className="flex items-center gap-2 text-sm">
      <Icon className={`w-4 h-4 ${cfg.text}`} />
      <span className="text-on-surface-variant">{label}</span>
      <span className={`font-bold ${cfg.text}`}>{count}</span>
    </div>
  )
}

function RecentRunRow({ run, type }: {
  run: GenerationRunOut | LessonReviewRunOut
  type: "generation" | "review"
}) {
  const isGen = type === "generation"
  const status = isGen ? (run as GenerationRunOut).status : (run as LessonReviewRunOut).status
  const cfg = isGen ? STATUS_COLORS[status as keyof typeof STATUS_COLORS] || STATUS_COLORS.queued : REVIEW_STATUS_COLORS[status as keyof typeof REVIEW_STATUS_COLORS] || REVIEW_STATUS_COLORS.open
  const Icon = cfg.icon
  const time = isGen ? (run as GenerationRunOut).queued_at : (run as LessonReviewRunOut).created_at
  const lessonId = isGen ? (run as GenerationRunOut).lesson_id : (run as LessonReviewRunOut).lesson_id
  const error = isGen ? (run as GenerationRunOut).error : null

  return (
    <Link
      href={isGen ? `/admin/content/${lessonId}` : `/admin/content/${lessonId}`}
      className="flex items-center gap-3 py-2 hover:bg-[#1d2a23] rounded-lg px-2 -mx-2 transition-colors group"
    >
      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${cfg.bg} ${cfg.border} shrink-0`}>
        <Icon className={`w-4 h-4 ${cfg.text}`} />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 text-sm">
          <span className="text-on-surface font-medium truncate">{isGen ? "Generation" : "Quality Review"}</span>
          <span className={`text-xs font-medium ${cfg.text}`}>{cfg.label}</span>
        </div>
        <div className="text-[11px] text-on-surface-variant truncate">
          Lesson {lessonId?.slice(0, 8)}...
          {error && <span className="text-red-400 ml-2">• {error.slice(0, 40)}...</span>}
        </div>
      </div>
      <div className="text-[11px] text-on-surface-variant shrink-0">
        {time ? new Date(time).toLocaleString() : "—"}
      </div>
      <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors shrink-0" />
    </Link>
  )
}

export default function AdminDashboardPage() {
  const [data, setData] = useState<AdminDashboardSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const load = async () => {
    try {
      setError(null)
      const result = await adminDashboardService.summary()
      setData(result)
    } catch (err) {
      setError(extractError(err, "Failed to load dashboard"))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleRefresh = () => {
    setRefreshing(true)
    load()
  }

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
        {error || "No dashboard data"}
      </div>
    )
  }

  const { generation_queue, content_quality, content_counts, recent_generation_runs, recent_review_runs } = data
  const totalQueue = generation_queue.total

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">Admin Dashboard</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Platform health, generation queue, and content quality at a glance.
          </p>
        </div>
        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="h-10 px-4 inline-flex items-center justify-center gap-2 rounded-lg border border-[#3a4a40]/30 text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-60 w-fit"
        >
          <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
          {refreshing ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {/* Generation Queue Health */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="flex items-center gap-2 text-lg font-bold text-on-surface">
            <Zap className="w-5 h-5 text-primary" /> Generation Queue
          </h2>
          {totalQueue > 0 && (
            <Link
              href="/admin/content"
              className="text-sm text-primary hover:underline flex items-center gap-1"
            >
              View all <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          )}
        </div>

        {totalQueue === 0 ? (
          <div className="text-center py-8 text-on-surface-variant">
            <Database className="w-10 h-10 mx-auto mb-3 opacity-50" />
            <p className="font-medium">No generation runs in queue</p>
            <p className="text-sm mt-1">Lessons generate on demand from the content editor.</p>
          </div>
        ) : (
          <div className="space-y-3">
            <QueueStatusRow label="Queued" count={generation_queue.pending} total={totalQueue} colorKey="queued" />
            <QueueStatusRow label="Generating" count={generation_queue.generating} total={totalQueue} colorKey="generating" />
            <QueueStatusRow label="Completed" count={generation_queue.completed} total={totalQueue} colorKey="generated" />
            <QueueStatusRow label="Failed" count={generation_queue.failed} total={totalQueue} colorKey="failed" />
          </div>
        )}

        {generation_queue.failed > 0 && (
          <div className="mt-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-red-400 mt-0.5 shrink-0" />
            <div className="text-sm text-red-300">
              <strong>{generation_queue.failed} failed run{generation_queue.failed > 1 ? "s" : ""}</strong> — open the lesson editor to retry or inspect errors.
            </div>
          </div>
        )}
      </div>

      {/* Content Quality */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
        <h2 className="flex items-center gap-2 text-lg font-bold text-on-surface mb-4">
          <ShieldCheck className="w-5 h-5 text-primary" /> Content Quality
        </h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-4">
          <StatCard
            icon={<FileText className="w-4 h-4" />}
            label="Reviewed"
            value={content_quality.reviewed}
            sub="Acknowledged + dismissed"
          />
          <StatCard
            icon={<Clock className="w-4 h-4" />}
            label="Pending Review"
            value={content_quality.pending_review}
            sub="Open review runs"
            trend={content_quality.pending_review > 0 ? "⚠ Needs attention" : undefined}
            trendUp={false}
          />
          <StatCard
            icon={<AlertCircle className="w-4 h-4" />}
            label="Failed Reviews"
            value={content_quality.failed_review}
            sub="Review execution failed"
            trend={content_quality.failed_review > 0 ? "⚠ Check logs" : undefined}
            trendUp={false}
          />
          <StatCard
            icon={<HelpCircle className="w-4 h-4" />}
            label="Never Reviewed"
            value={content_quality.skipped_review}
            sub="Skipped at generation"
          />
        </div>

        {content_quality.orphaned_attempts > 0 && (
          <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 flex items-center gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-300 shrink-0" />
            <div className="text-sm text-amber-300">
              <strong>{content_quality.orphaned_attempts} orphaned exercise attempt{content_quality.orphaned_attempts > 1 ? "s" : ""}</strong> — learner history detached from exercises (expected after regeneration). A sudden jump signals content churn.
            </div>
          </div>
        )}
      </div>

      {/* Content Counts */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard
          icon={<BookOpen className="w-4 h-4" />}
          label="Technologies"
          value={content_counts.technologies}
          sub={`${content_counts.frameworks} learning paths`}
        />
        <StatCard
          icon={<Database className="w-4 h-4" />}
          label="Lessons"
          value={content_counts.lessons}
          sub={`${content_counts.published} published · ${content_counts.draft} draft`}
        />
        <StatCard
          icon={<Zap className="w-4 h-4" />}
          label="Generating"
          value={content_counts.generating}
          sub="Currently in progress"
        />
        <StatCard
          icon={<ShieldCheck className="w-4 h-4" />}
          label="Domains"
          value={content_counts.domains}
          sub="Curriculum structure nodes"
        />
      </div>

      {/* Recent Activity */}
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-on-surface mb-4">
            <RotateCcw className="w-4 h-4 text-primary" /> Recent Generation Runs
          </h3>
          {recent_generation_runs.length === 0 ? (
            <p className="text-sm text-on-surface-variant py-6 text-center">No generation runs yet.</p>
          ) : (
            <div className="divide-y divide-[#3a4a40]/10">
              {recent_generation_runs.map((run) => (
                <RecentRunRow key={run.id} run={run} type="generation" />
              ))}
            </div>
          )}
        </div>

        <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-on-surface mb-4">
            <ShieldCheck className="w-4 h-4 text-primary" /> Recent Quality Reviews
          </h3>
          {recent_review_runs.length === 0 ? (
            <p className="text-sm text-on-surface-variant py-6 text-center">No quality reviews yet.</p>
          ) : (
            <div className="divide-y divide-[#3a4a40]/10">
              {recent_review_runs.map((run) => (
                <RecentRunRow key={run.id} run={run} type="review" />
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
        <h2 className="flex items-center gap-2 text-lg font-bold text-on-surface mb-4">
          <ExternalLink className="w-5 h-5 text-primary" /> Quick Actions
        </h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <Link
            href="/admin"
            className="p-4 rounded-xl border border-[#3a4a40]/20 hover:border-primary/40 hover:bg-[#1d2a23] transition-all text-left"
          >
            <div className="flex items-center gap-2 text-on-surface font-medium">
              <BookOpen className="w-5 h-5 text-primary" />
              Content Library
            </div>
            <p className="text-sm text-on-surface-variant mt-1">Manage technologies, domains, frameworks</p>
          </Link>
          <Link
            href="/admin/analytics"
            className="p-4 rounded-xl border border-[#3a4a40]/20 hover:border-primary/40 hover:bg-[#1d2a23] transition-all text-left"
          >
            <div className="flex items-center gap-2 text-on-surface font-medium">
              <TrendingUp className="w-5 h-5 text-primary" />
              Analytics
            </div>
            <p className="text-sm text-on-surface-variant mt-1">Detailed platform metrics & trends</p>
          </Link>
          <Link
            href="/admin/users"
            className="p-4 rounded-xl border border-[#3a4a40]/20 hover:border-primary/40 hover:bg-[#1d2a23] transition-all text-left"
          >
            <div className="flex items-center gap-2 text-on-surface font-medium">
              <ShieldCheck className="w-5 h-5 text-primary" />
              Users
            </div>
            <p className="text-sm text-on-surface-variant mt-1">Manage accounts & roles</p>
          </Link>
          <Link
            href="/admin/trash"
            className="p-4 rounded-xl border border-[#3a4a40]/20 hover:border-primary/40 hover:bg-[#1d2a23] transition-all text-left"
          >
            <div className="flex items-center gap-2 text-on-surface font-medium">
              <AlertTriangle className="w-5 h-5 text-amber-300" />
              Trash / Restore
            </div>
            <p className="text-sm text-on-surface-variant mt-1">Recover deleted content</p>
          </Link>
        </div>
      </div>
    </div>
  )
}