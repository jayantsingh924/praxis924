/*
 * Praxis924 — admin: durable generation run history (audit trail).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { History, CheckCircle2, XCircle, Clock, Loader2 } from "lucide-react"
import { GenerationRun } from "../../../../../services/admin-service"

const RUN_STATUS: Record<string, { cls: string; Icon: typeof CheckCircle2; spin?: boolean }> = {
  queued: { cls: "text-slate-300 bg-slate-500/15", Icon: Clock },
  generating: { cls: "text-sky-300 bg-sky-500/15", Icon: Loader2, spin: true },
  generated: { cls: "text-emerald-300 bg-emerald-500/15", Icon: CheckCircle2 },
  failed: { cls: "text-red-300 bg-red-500/15", Icon: XCircle },
}

const RUN_KIND_LABEL: Record<string, string> = {
  generate: "Generate",
  fill_gaps: "Fill gaps",
  revise: "Revise",
}

function fmtDuration(start?: string | null, end?: string | null): string | null {
  if (!start || !end) return null
  const ms = new Date(end).getTime() - new Date(start).getTime()
  if (isNaN(ms) || ms < 0) return null
  const s = ms / 1000
  return s < 60 ? `${s.toFixed(1)}s` : `${Math.floor(s / 60)}m ${Math.round(s % 60)}s`
}

export function RunHistory({ runs }: { runs: GenerationRun[] }) {
  const [open, setOpen] = useState(false)
  if (runs.length === 0) return null

  return (
    <div>
      <button onClick={() => setOpen((s) => !s)} className="inline-flex items-center gap-2 text-xs text-on-surface-variant hover:text-on-surface">
        <History className="w-4 h-4" /> {open ? "Hide" : "Show"} generation history ({runs.length})
      </button>
      {open && (
        <div className="mt-2 space-y-1.5">
          {runs.map((run) => {
            const meta = RUN_STATUS[run.status] || RUN_STATUS.queued
            const { Icon } = meta
            const duration = fmtDuration(run.started_at, run.finished_at)
            const when = run.queued_at ? new Date(run.queued_at).toLocaleString() : null
            return (
              <div key={run.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-lg px-3 py-2 text-xs">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-on-surface-variant">{RUN_KIND_LABEL[run.kind] || run.kind} · Attempt {run.attempt}</span>
                  <span className={`inline-flex items-center gap-1 uppercase tracking-wider px-1.5 py-0.5 rounded ${meta.cls}`}>
                    <Icon className={`w-3 h-3 ${meta.spin ? "animate-spin" : ""}`} />
                    {run.status}
                  </span>
                  {duration && <span className="text-on-surface-variant">· {duration}</span>}
                  {run.chunks_used > 0 && <span className="text-on-surface-variant">· {run.chunks_used} source chunk(s)</span>}
                  {when && <span className="text-on-surface-variant/60 ml-auto">{when}</span>}
                </div>
                {run.result_summary && <p className="mt-1 text-on-surface-variant/90 break-words">{run.result_summary}</p>}
                {run.error && <p className="mt-1 text-red-300/90 break-words">{run.error}</p>}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
