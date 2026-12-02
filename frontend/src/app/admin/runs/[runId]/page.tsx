/*
 * Praxis924 — admin: generation run detail.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import {
  ArrowLeft, Loader2, CheckCircle, AlertCircle, Clock, RotateCcw,
  Database, Zap, FileText, ChevronRight, Copy, AlertTriangle,
  ExternalLink,
} from "lucide-react"
import { adminDashboardService, GenerationRunOut } from "../../../../services/admin-dashboard-service"
import { extractError } from "../../../../services/admin-service"
import { parseUtc } from "../../../../utils/date"

const STATUS_CONFIG = {
  queued: { label: "Queued", icon: Clock, bg: "bg-amber-500/10", text: "text-amber-300", border: "border-amber-500/20" },
  generating: { label: "Generating", icon: RotateCcw, bg: "bg-blue-500/10", text: "text-blue-300", border: "border-blue-500/20" },
  generated: { label: "Completed", icon: CheckCircle, bg: "bg-emerald-500/10", text: "text-emerald-300", border: "border-emerald-500/20" },
  failed: { label: "Failed", icon: AlertCircle, bg: "bg-red-500/10", text: "text-red-300", border: "border-red-500/20" },
} as const

export default function AdminGenerationRunDetailPage() {
  const params = useParams<{ runId: string }>()
  const router = useRouter()
  const runId = params?.runId

  const [run, setRun] = useState<GenerationRunOut | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!runId) return
    let active = true
    const load = async () => {
      setLoading(true)
      try {
        const data = await adminDashboardService.getGenerationRun(runId)
        if (active) {
          setRun(data)
          setError(null)
        }
      } catch (err) {
        if (active) setError(extractError(err, "Failed to load generation run"))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [runId])

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <Loader2 className="w-7 h-7 text-primary animate-spin" />
      </div>
    )
  }

  if (error || !run) {
    return (
      <div className="space-y-4">
        <Link href="/admin/dashboard" className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface">
          <ArrowLeft className="w-4 h-4" /> Back to dashboard
        </Link>
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">
          {error || "Generation run not found"}
        </div>
      </div>
    )
  }

  const cfg = STATUS_CONFIG[run.status as keyof typeof STATUS_CONFIG] || STATUS_CONFIG.queued
  const Icon = cfg.icon
  const duration = run.started_at && run.finished_at
    ? Math.round((new Date(run.finished_at).getTime() - new Date(run.started_at).getTime()) / 1000)
    : null

  const formatDuration = (seconds: number | null) => {
    if (!seconds) return "—"
    if (seconds < 60) return `${seconds}s`
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    if (mins < 60) return `${mins}m ${secs}s`
    const hours = Math.floor(mins / 60)
    return `${hours}h ${mins % 60}m`
  }

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text)
  }

  return (
    <div className="space-y-8 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/admin/dashboard" className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface">
          <ArrowLeft className="w-4 h-4" /> Back to dashboard
        </Link>
        <div className="flex items-center gap-2">
          <Link
            href={`/admin/content/${run.lesson_id}`}
            className="inline-flex items-center gap-2 bg-[#18221d] border border-[#3a4a40]/30 text-on-surface px-4 py-2 rounded-lg text-sm font-bold hover:bg-[#20302a] transition-all"
          >
            <ExternalLink className="w-4 h-4" /> Open Lesson Editor
          </Link>
        </div>
      </div>

      {/* Header */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-on-surface">Generation Run</h1>
            <p className="text-sm text-on-surface-variant mt-1 font-mono text-xs">{run.id}</p>
          </div>
          <div className="flex items-center gap-3">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${cfg.bg} ${cfg.border}`}>
              <Icon className={`w-6 h-6 ${cfg.text}`} />
            </div>
            <div className="text-right">
              <div className={`text-lg font-bold ${cfg.text}`}>{cfg.label}</div>
              <div className="text-xs text-on-surface-variant">
                {run.kind} · Attempt #{run.attempt}
              </div>
            </div>
          </div>
        </div>

        {run.error && (
          <div className="mt-4 p-4 rounded-lg bg-red-500/10 border border-red-500/20 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-red-400 mt-0.5 shrink-0" />
            <div className="text-sm text-red-300">
              <strong>Error:</strong> {run.error}
            </div>
          </div>
        )}

        {run.result_summary && run.status === "generated" && (
          <div className="mt-4 p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-start gap-3">
            <CheckCircle className="w-5 h-5 text-emerald-400 mt-0.5 shrink-0" />
            <div className="text-sm text-emerald-300">
              <strong>Result:</strong> {run.result_summary}
            </div>
          </div>
        )}
      </div>

      {/* Timeline */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
        <h2 className="flex items-center gap-2 text-lg font-bold text-on-surface mb-4">
          <Clock className="w-5 h-5 text-primary" /> Timeline
        </h2>
        <div className="space-y-4">
          <TimelineItem
            label="Queued"
            time={run.queued_at}
            icon={<Clock className="w-4 h-4 text-amber-300" />}
            active={!!run.queued_at}
            description="Run enqueued, waiting for worker slot"
          />
          <TimelineItem
            label="Started"
            time={run.started_at}
            icon={<RotateCcw className="w-4 h-4 text-blue-300" />}
            active={!!run.started_at}
            description="DBOS workflow began execution"
          />
          <TimelineItem
            label={run.status === "failed" ? "Failed" : "Completed"}
            time={run.finished_at}
            icon={
              run.status === "failed"
                ? <AlertCircle className="w-4 h-4 text-red-300" />
                : <CheckCircle className="w-4 h-4 text-emerald-300" />
            }
            active={!!run.finished_at}
            description={
              run.status === "failed"
                ? "Workflow errored (re-runnable from lesson editor)"
                : "Workflow completed successfully"
            }
          />
        </div>
        {duration && (
          <div className="mt-4 p-3 rounded-lg bg-[#0f1714] border border-[#3a4a40]/20 flex items-center gap-3">
            <Zap className="w-5 h-5 text-primary" />
            <div>
              <div className="text-xs text-on-surface-variant">Total execution time</div>
              <div className="text-lg font-bold text-on-surface">{formatDuration(duration)}</div>
            </div>
          </div>
        )}
      </div>

      {/* Details Grid */}
      <div className="grid lg:grid-cols-2 gap-4">
        <DetailCard title="Run Details" icon={<Database className="w-4 h-4" />}>
          <dl className="space-y-3">
            <DetailRow label="Run ID" value={run.id} copyable />
            <DetailRow label="Lesson ID" value={run.lesson_id} copyable />
            <DetailRow label="Workflow ID" value={run.workflow_id || "—"} copyable />
            <DetailRow label="Kind" value={run.kind} />
            <DetailRow label="Attempt" value={`#${run.attempt}`} />
            <DetailRow label="Chunks Used" value={String(run.chunks_used)} />
          </dl>
        </DetailCard>

        <DetailCard title="Timestamps" icon={<Clock className="w-4 h-4" />}>
          <dl className="space-y-3">
            <DetailRow label="Queued At" value={run.queued_at ? parseUtc(run.queued_at).toLocaleString() : "—"} />
            <DetailRow label="Started At" value={run.started_at ? parseUtc(run.started_at).toLocaleString() : "—"} />
            <DetailRow label="Finished At" value={run.finished_at ? parseUtc(run.finished_at).toLocaleString() : "—"} />
          </dl>
        </DetailCard>
      </div>

      {/* Actions */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
        <h3 className="text-sm font-bold text-on-surface mb-3">Actions</h3>
        <div className="flex flex-wrap gap-3">
          <Link
            href={`/admin/content/${run.lesson_id}`}
            className="inline-flex items-center gap-2 bg-primary text-[#04261b] px-4 py-2 rounded-lg text-sm font-bold hover:opacity-90"
          >
            <ExternalLink className="w-4 h-4" /> Open Lesson Editor
          </Link>
          {run.status === "failed" && (
            <button
              className="inline-flex items-center gap-2 bg-amber-500/20 text-amber-300 border border-amber-500/30 px-4 py-2 rounded-lg text-sm font-bold hover:bg-amber-500/30"
              disabled
            >
              <RotateCcw className="w-4 h-4" /> Retry (from lesson editor)
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

function TimelineItem({
  label, time, icon, active, description,
}: { label: string; time: string | null; icon: React.ReactNode; active: boolean; description: string }) {
  return (
    <div className="flex items-start gap-3 relative">
      <div className="flex flex-col items-center shrink-0">
        <div className={`w-8 h-8 rounded-full flex items-center justify-center border-2 ${
          active ? "border-primary bg-primary text-[#04261b]" : "border-[#3a4a40] bg-[#0f1714] text-on-surface-variant"
        }`}>
          {icon}
        </div>
        <div className="w-0.5 h-full bg-[#3a4a40] mt-1" />
      </div>
      <div className="flex-1 min-w-0 pt-0.5">
        <div className="flex items-center gap-2">
          <span className={`font-medium text-sm ${active ? "text-on-surface" : "text-on-surface-variant"}`}>{label}</span>
          {time && <span className="text-xs text-on-surface-variant font-mono">{parseUtc(time).toLocaleString()}</span>}
        </div>
        <div className="text-xs text-on-surface-variant mt-0.5 ml-10">{description}</div>
      </div>
    </div>
  )
}

function DetailCard({
  title, icon, children,
}: { title: string; icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex items-center gap-2 text-sm font-bold text-on-surface mb-4">
        <span className="text-primary">{icon}</span> {title}
      </div>
      {children}
    </div>
  )
}

function DetailRow({ label, value, copyable }: { label: string; value: string; copyable?: boolean }) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-[#3a4a40]/10 last:border-0">
      <dt className="text-xs text-on-surface-variant">{label}</dt>
      <dd className="flex items-center gap-2 text-sm text-on-surface font-mono text-xs truncate max-w-[70%]">
        <span>{value}</span>
        {copyable && value !== "—" && (
          <button
            onClick={() => copyToClipboard(value)}
            className="p-1 text-on-surface-variant hover:text-primary transition-colors"
            title="Copy"
          >
            <Copy className="w-3.5 h-3.5" />
          </button>
        )}
      </dd>
    </div>
  )
}

function copyToClipboard(text: string) {
  navigator.clipboard.writeText(text)
}