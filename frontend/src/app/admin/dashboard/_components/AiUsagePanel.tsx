/*
 * Praxis924 — admin dashboard: AI cost, speed and prompt usage, read from Langfuse.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Loader2, Sparkles, ExternalLink, AlertTriangle, Info } from "lucide-react"
import type { AiUsage } from "@/domains/curriculum/api/admin-dashboard-service"

export const AI_USAGE_RANGES = [7, 30] as const

/** Trace names are code identifiers; the admin reads them as features. */
const FEATURE_LABELS: Record<string, string> = {
  "generate-lesson": "Lesson generation",
  "fill-lesson-gaps": "Fill lesson gaps",
  "revise-lesson": "Lesson revision",
  "lucy-chat-turn": "Lucy chat",
  "explain-code": "Explain code",
  "explain-differently": "Explain differently",
  "plan-curriculum": "Curriculum planner",
  "plan-lessons": "Lesson planner",
  "plan-skill-build": "Skill build planner",
  "generate-curriculum-roadmap": "Curriculum roadmap",
  // llm_service's default feature: a call made outside any named workflow.
  chat: "Other AI calls",
}

/** Small AI costs are fractions of a cent; two decimals would show them all as $0.00. */
export function formatCost(value: number | null | undefined): string {
  if (value == null) return "—"
  if (value === 0) return "$0"
  if (value < 0.01) return `$${value.toFixed(4)}`
  return `$${value.toFixed(2)}`
}

function formatSeconds(value: number | null | undefined): string {
  if (value == null) return "—"
  if (value < 60) return `${value.toFixed(1)}s`
  const minutes = Math.floor(value / 60)
  return `${minutes}m ${String(Math.round(value % 60)).padStart(2, "0")}s`
}

function Tile({ label, value, sub }: { label: string; value: string; sub: string }) {
  return (
    <div className="rounded-xl border border-[#3a4a40]/20 bg-[#0f1714]/40 p-4">
      <div className="text-xs text-on-surface-variant">{label}</div>
      <div className="mt-1 text-2xl font-bold text-on-surface">{value}</div>
      <div className="mt-0.5 text-[11px] text-on-surface-variant">{sub}</div>
    </div>
  )
}

export function AiUsagePanel({ usage, loading, days, onDaysChange }: {
  usage: AiUsage | null
  loading: boolean
  days: number
  onDaysChange: (days: number) => void
}) {
  const projectUrl = usage?.trace_url_base?.replace(/traces\/$/, "") ?? null
  const ready = usage?.enabled && !usage.error && usage.totals
  const features = usage?.features ?? []
  const prompts = usage?.prompts ?? []
  const drift = usage?.prompt_drift ?? []
  const maxCost = Math.max(...features.map((f) => f.cost), 0)

  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <h2 className="flex items-center gap-2 text-lg font-bold text-on-surface">
          <Sparkles className="w-5 h-5 text-primary" /> AI Usage
          {usage?.environment && (
            <span
              className="text-[11px] font-medium px-2 py-0.5 rounded-full border border-[#3a4a40]/30 text-on-surface-variant"
              title="Only traces from this environment are counted"
            >
              {usage.environment}
            </span>
          )}
        </h2>
        <div className="flex items-center gap-3">
          <div className="inline-flex rounded-lg border border-[#3a4a40]/30 p-0.5" role="group" aria-label="Time range">
            {AI_USAGE_RANGES.map((range) => (
              <button
                key={range}
                onClick={() => onDaysChange(range)}
                aria-pressed={days === range}
                className={`px-3 py-1 text-xs rounded-md transition-colors ${
                  days === range ? "bg-primary/15 text-primary font-semibold" : "text-on-surface-variant hover:text-on-surface"
                }`}
              >
                {range} days
              </button>
            ))}
          </div>
          {projectUrl && (
            <a
              href={projectUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-primary hover:underline inline-flex items-center gap-1"
            >
              Open Langfuse <ExternalLink className="w-3.5 h-3.5" />
            </a>
          )}
        </div>
      </div>

      {loading && !usage ? (
        <div className="flex justify-center py-8">
          <Loader2 className="w-5 h-5 text-primary animate-spin" />
        </div>
      ) : !usage?.enabled ? (
        <p className="text-sm text-on-surface-variant py-4 flex items-start gap-2">
          <Info className="w-4 h-4 mt-0.5 shrink-0" />
          AI usage appears here once Langfuse tracing is configured (LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY).
        </p>
      ) : usage.error ? (
        <p className="text-sm text-amber-300 py-4 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" /> {usage.error}
        </p>
      ) : ready ? (
        <div className={`space-y-5 transition-opacity ${loading ? "opacity-60" : ""}`}>
          {drift.length > 0 && (
            <div className="text-sm text-amber-300 flex items-start gap-2 rounded-lg border border-amber-400/20 bg-amber-400/5 p-3">
              <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
              <span>
                {drift.length} prompt{drift.length === 1 ? " was" : "s were"} changed in Langfuse but not in the code:{" "}
                <span className="font-mono text-xs break-all">{drift.join(", ")}</span>. Copy the change into
                prompts.py, or the next prompt push will overwrite it.
              </span>
            </div>
          )}
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            <Tile label="AI cost" value={formatCost(usage.totals!.cost)} sub={`Last ${usage.days} days`} />
            <Tile
              label="Cost per lesson"
              value={formatCost(usage.lessons?.avg_cost)}
              sub={`${usage.lessons?.runs ?? 0} lesson generation${usage.lessons?.runs === 1 ? "" : "s"}`}
            />
            <Tile label="Time per lesson" value={formatSeconds(usage.lessons?.avg_seconds)} sub="Average, start to finish" />
            <Tile
              label="Lesson quality"
              value={usage.lessons?.avg_review_score != null ? `${usage.lessons.avg_review_score.toFixed(1)} / 10` : "—"}
              sub={`Automatic review, ${usage.lessons?.reviewed ?? 0} lesson${usage.lessons?.reviewed === 1 ? "" : "s"}`}
            />
            <Tile
              label="AI calls"
              value={usage.totals!.calls.toLocaleString()}
              sub={`${usage.totals!.tokens.toLocaleString()} tokens`}
            />
          </div>

          {features.length === 0 ? (
            <p className="text-sm text-on-surface-variant text-center py-4">No AI activity in this period.</p>
          ) : (
            <div className="grid lg:grid-cols-2 gap-5">
              <div>
                <h3 className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-2">By feature</h3>
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-[11px] text-on-surface-variant text-left">
                      <th className="font-medium py-1">Feature</th>
                      <th className="font-medium py-1 text-right">Runs</th>
                      <th className="font-medium py-1 text-right">Avg time</th>
                      <th className="font-medium py-1 text-right">Cost</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#3a4a40]/10">
                    {features.map((f) => (
                      <tr key={f.name}>
                        <td className="py-1.5 pr-2">
                          <div className="text-on-surface">{FEATURE_LABELS[f.name] ?? f.name}</div>
                          <div className="h-1 mt-1 rounded-full bg-[#0f1714] overflow-hidden">
                            <div
                              className="h-full rounded-full bg-primary/60"
                              style={{ width: `${maxCost > 0 ? Math.max((f.cost / maxCost) * 100, f.cost > 0 ? 2 : 0) : 0}%` }}
                            />
                          </div>
                        </td>
                        <td className="py-1.5 text-right text-on-surface-variant">{f.runs}</td>
                        <td className="py-1.5 text-right text-on-surface-variant">{formatSeconds(f.avg_seconds)}</td>
                        <td className="py-1.5 text-right text-on-surface font-medium">{formatCost(f.cost)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div>
                <h3 className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-2">
                  Most expensive prompts
                </h3>
                {prompts.length === 0 ? (
                  <p className="text-sm text-on-surface-variant py-2">
                    No calls linked to a Langfuse prompt yet (needs LANGFUSE_PROMPTS_ENABLED).
                  </p>
                ) : (
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-[11px] text-on-surface-variant text-left">
                        <th className="font-medium py-1">Prompt</th>
                        <th className="font-medium py-1 text-right">Calls</th>
                        <th className="hidden sm:table-cell font-medium py-1 pl-2 text-right" title="Average cost of one call: compare versions of the same prompt">
                          Per call
                        </th>
                        <th className="font-medium py-1 text-right">Cost</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#3a4a40]/10">
                      {prompts.map((p) => (
                        <tr key={`${p.name}-${p.version}`}>
                          <td className="py-1.5 pr-2 min-w-0">
                            <span className="text-on-surface break-all">{p.name}</span>
                            {p.version != null && (
                              <span className="ml-1.5 text-[11px] text-primary">v{p.version}</span>
                            )}
                            <div className="text-[11px] text-on-surface-variant">{formatSeconds(p.avg_seconds)} avg</div>
                          </td>
                          <td className="py-1.5 text-right text-on-surface-variant">{p.calls}</td>
                          <td className="hidden sm:table-cell py-1.5 pl-2 text-right text-on-surface-variant">
                            {formatCost(p.calls ? p.cost / p.calls : null)}
                          </td>
                          <td className="py-1.5 pl-2 text-right text-on-surface font-medium">{formatCost(p.cost)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          )}

          <p className="text-[11px] text-on-surface-variant">
            From Langfuse, refreshed every 5 minutes. Answers served from the app&apos;s cache cost nothing and are not counted as calls.
          </p>
        </div>
      ) : null}
    </div>
  )
}
