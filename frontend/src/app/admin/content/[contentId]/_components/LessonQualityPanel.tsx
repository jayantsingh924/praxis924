/*
 * Praxis924 — admin: Lesson Quality panel (independent AI review + validators).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Advisory only — surfaces the latest review's scores, a quality badge, findings
 * and suggestions, plus a collapsed history of prior runs. Never gates publish.
 */
"use client"

import { useMemo, useState } from "react"
import {
  ShieldCheck, Loader2, ChevronDown, ChevronRight, AlertTriangle,
  Lightbulb, CheckCircle2, History,
} from "lucide-react"
import { LessonReviewRun, ReviewRunStatus } from "../../../../../services/admin-service"

type Badge = { label: string; cls: string }

/** Quality badge from the weighted overall_score (0-10). */
function badgeFor(score: number | null | undefined): Badge {
  if (score == null) return { label: "Not reviewed", cls: "text-slate-300 bg-slate-500/15" }
  if (score >= 9) return { label: "Excellent", cls: "text-emerald-300 bg-emerald-500/15" }
  if (score >= 7.5) return { label: "Good", cls: "text-teal-300 bg-teal-500/15" }
  if (score >= 6) return { label: "Acceptable", cls: "text-amber-300 bg-amber-500/15" }
  if (score >= 4) return { label: "Needs Review", cls: "text-orange-300 bg-orange-500/15" }
  return { label: "Major Issues", cls: "text-red-300 bg-red-500/15" }
}

const STATUS_LABEL: Record<ReviewRunStatus, string> = {
  open: "Open",
  acknowledged: "Acknowledged",
  dismissed: "Dismissed",
}

function ScorePill({ label, value }: { label: string; value: number | null | undefined }) {
  return (
    <div className="rounded-lg bg-[#0f1714] border border-[#3a4a40]/25 px-3 py-2 text-center">
      <div className="text-lg font-bold text-on-surface tabular-nums">{value != null ? value.toFixed(1) : "—"}</div>
      <div className="text-[10px] uppercase tracking-wider text-on-surface-variant mt-0.5">{label}</div>
    </div>
  )
}

function fmtWhen(iso?: string | null): string {
  if (!iso) return ""
  const d = new Date(iso)
  return isNaN(d.getTime()) ? "" : d.toLocaleString()
}

export function LessonQualityPanel({
  anchorId,
  reviewRuns,
  busy,
  onRunReview,
  onSetStatus,
}: {
  anchorId?: string
  reviewRuns: LessonReviewRun[]
  busy: boolean
  onRunReview: () => void
  onSetStatus: (runId: string, status: ReviewRunStatus) => void
}) {
  const [historyOpen, setHistoryOpen] = useState(false)
  const [dismissed, setDismissed] = useState<Set<string>>(new Set())

  const latest = reviewRuns[0] ?? null
  const prior = reviewRuns.slice(1)
  const badge = badgeFor(latest?.overall_score)

  // Merge Layer-1 validator findings + Layer-2 AI findings into one list.
  const findings = useMemo(() => {
    if (!latest) return [] as { key: string; severity: string; area: string; note: string; confidence: number | null; kind: "validator" | "ai" }[]
    const v = (latest.validator_results ?? []).map((f, i) => ({
      key: `v-${i}`, severity: f.severity, area: f.area, note: f.note, confidence: null, kind: "validator" as const,
    }))
    const a = (latest.ai_review?.findings ?? []).map((f, i) => ({
      key: `a-${i}`, severity: f.severity, area: f.area, note: f.note, confidence: f.confidence, kind: "ai" as const,
    }))
    return [...v, ...a]
  }, [latest])

  const suggestions = (latest?.ai_review?.suggestions ?? []).filter((_, i) => !dismissed.has(`s-${i}`))

  return (
    <section id={anchorId} className="rounded-xl bg-[#18221d] border border-[#3a4a40]/25 p-4 sm:p-5 space-y-4 scroll-mt-24">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <h2 className="text-lg font-bold text-on-surface inline-flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-primary" /> Lesson Quality
        </h2>
        <button
          onClick={onRunReview}
          disabled={busy}
          className="inline-flex items-center gap-1.5 text-xs font-bold px-3 h-8 rounded-lg border border-[#3a4a40]/40 text-on-surface-variant hover:text-primary hover:border-primary/40 transition-all disabled:opacity-60"
          title="Run an independent AI review now"
        >
          {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5" />}
          {busy ? "Reviewing…" : latest ? "Re-review" : "Run review"}
        </button>
      </div>

      {!latest ? (
        <p className="text-sm text-on-surface-variant">
          No independent review yet. Single-lesson generation reviews automatically;
          bulk <strong>generate-all</strong> skips it. Click <strong>Run review</strong> to review this lesson now.
        </p>
      ) : (
        <>
          {/* Overall badge + triage */}
          <div className="flex items-center gap-3 flex-wrap">
            <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-sm font-bold ${badge.cls}`}>
              {badge.label}
            </span>
            <span className="text-sm text-on-surface-variant">
              Overall <strong className="text-on-surface tabular-nums">{latest.overall_score?.toFixed(1) ?? "—"}</strong>/10
            </span>
            <div className="ml-auto flex items-center gap-1.5">
              {(["acknowledged", "dismissed"] as ReviewRunStatus[]).map((s) => (
                <button
                  key={s}
                  onClick={() => onSetStatus(latest.id, latest.status === s ? "open" : s)}
                  className={`text-[11px] font-semibold px-2 h-7 rounded-md border transition-all ${
                    latest.status === s
                      ? "border-primary/50 text-primary bg-primary/10"
                      : "border-[#3a4a40]/40 text-on-surface-variant hover:text-on-surface"
                  }`}
                >
                  {STATUS_LABEL[s]}
                </button>
              ))}
            </div>
          </div>

          {/* Per-dimension scores */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <ScorePill label="Accuracy" value={latest.accuracy_score} />
            <ScorePill label="Pedagogy" value={latest.pedagogy_score} />
            <ScorePill label="Completeness" value={latest.completeness_score} />
            <ScorePill label="Beginner" value={latest.beginner_score} />
          </div>

          {/* Findings */}
          {findings.length > 0 && (
            <div className="space-y-1.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant">Findings ({findings.length})</h3>
              {findings.map((f) => {
                const lowConfidence = f.kind === "ai" && f.confidence != null && f.confidence < 0.5
                const strong = f.severity === "error" || f.severity === "high"
                return (
                  <div
                    key={f.key}
                    className={`flex items-start gap-2 rounded-lg border px-3 py-2 text-xs ${
                      strong ? "border-red-500/25 bg-red-500/5" : "border-[#3a4a40]/25 bg-[#0f1714]"
                    } ${lowConfidence ? "opacity-55" : ""}`}
                  >
                    <AlertTriangle className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${strong ? "text-red-300" : "text-amber-300"}`} />
                    <div className="min-w-0">
                      <span className="uppercase tracking-wider text-[10px] text-on-surface-variant mr-1.5">{f.area}</span>
                      <span className="text-on-surface break-words">{f.note}</span>
                      {f.confidence != null && (
                        <span className="text-on-surface-variant/60 ml-1.5">· {Math.round(f.confidence * 100)}% confidence</span>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          {/* Suggestions (dismissible) */}
          {suggestions.length > 0 && (
            <div className="space-y-1.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant">Suggestions</h3>
              {suggestions.map((s) => {
                const idx = (latest.ai_review?.suggestions ?? []).indexOf(s)
                return (
                  <div key={idx} className="flex items-start gap-2 rounded-lg border border-primary/20 bg-primary/5 px-3 py-2 text-xs">
                    <Lightbulb className="w-3.5 h-3.5 mt-0.5 shrink-0 text-primary" />
                    <div className="min-w-0 flex-1">
                      {s.issue && <p className="text-on-surface-variant break-words">{s.issue}</p>}
                      <p className="text-on-surface break-words">{s.recommendation}</p>
                    </div>
                    <button
                      onClick={() => setDismissed((prev) => new Set(prev).add(`s-${idx}`))}
                      className="shrink-0 text-on-surface-variant/60 hover:text-on-surface"
                      title="Dismiss suggestion"
                    >
                      ✕
                    </button>
                  </div>
                )
              })}
            </div>
          )}

          {findings.length === 0 && (
            <p className="text-sm text-emerald-300/90 inline-flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" /> No issues flagged.
            </p>
          )}

          <p className="text-[11px] text-on-surface-variant/60">
            {fmtWhen(latest.created_at)}
            {latest.review_provider && latest.review_provider !== "none" && ` · ${latest.review_provider}`}
            {latest.review_model && latest.review_model !== "none" && ` / ${latest.review_model}`}
            {latest.review_duration_ms != null && ` · ${(latest.review_duration_ms / 1000).toFixed(1)}s`}
          </p>

          {/* Prior runs */}
          {prior.length > 0 && (
            <div>
              <button
                onClick={() => setHistoryOpen((o) => !o)}
                className="inline-flex items-center gap-1.5 text-xs text-on-surface-variant hover:text-on-surface"
              >
                {historyOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                <History className="w-3.5 h-3.5" /> {historyOpen ? "Hide" : "Show"} review history ({prior.length})
              </button>
              {historyOpen && (
                <div className="mt-2 space-y-1.5">
                  {prior.map((run) => {
                    const b = badgeFor(run.overall_score)
                    return (
                      <div key={run.id} className="flex items-center gap-2 flex-wrap rounded-lg bg-[#0f1714] border border-[#3a4a40]/20 px-3 py-2 text-xs">
                        <span className={`inline-flex items-center px-1.5 py-0.5 rounded ${b.cls}`}>{b.label}</span>
                        <span className="text-on-surface-variant">
                          {run.overall_score?.toFixed(1) ?? "—"}/10 · {run.finding_count} finding(s)
                        </span>
                        <span className="text-on-surface-variant/60">· {STATUS_LABEL[run.status]}</span>
                        <span className="text-on-surface-variant/60 ml-auto">{fmtWhen(run.created_at)}</span>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )}
        </>
      )}
    </section>
  )
}
