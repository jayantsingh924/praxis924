/*
 * Praxis924 — admin: learner-flagged content issue reports for this lesson.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { ChevronDown, Flag } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { IssueReportOut } from "@/domains/curriculum/types"

const REASON_LABELS: Record<string, string> = {
  incorrect: "Incorrect",
  outdated: "Outdated",
  unclear: "Unclear",
  other: "Other",
}

export function IssueReportsPanel({ anchorId, contentId }: { anchorId: string; contentId: string }) {
  const [open, setOpen] = useState(false)
  const [reports, setReports] = useState<IssueReportOut[]>([])
  const [loading, setLoading] = useState(false)
  const [updating, setUpdating] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    adminService.listIssueReports(contentId).then(setReports).finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [contentId])

  const setStatus = async (reportId: string, status: "resolved" | "dismissed") => {
    setUpdating(reportId)
    try {
      await adminService.updateIssueReportStatus(reportId, status)
      setReports((rs) => rs.filter((r) => r.id !== reportId))
    } finally {
      setUpdating(null)
    }
  }

  if (!loading && reports.length === 0) return null

  return (
    <section id={anchorId} className="scroll-mt-32">
      <button onClick={() => setOpen((o) => !o)} className="flex items-center gap-2 text-lg font-bold text-on-surface hover:text-primary transition-colors">
        <ChevronDown className={`w-4 h-4 transition-transform ${open ? "" : "-rotate-90"}`} />
        <Flag className="w-4 h-4 text-amber-400" />
        Open content issue reports ({reports.length})
      </button>
      {open && (
        <div className="mt-3 space-y-2">
          {reports.map((r) => (
            <div key={r.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-lg p-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs uppercase tracking-wider px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300">
                  {REASON_LABELS[r.reason] || r.reason}
                </span>
                <span className="text-[10px] text-on-surface-variant">{new Date(r.created_at).toLocaleDateString()}</span>
              </div>
              {r.note && <p className="mt-1.5 text-sm text-on-surface-variant whitespace-pre-wrap">{r.note}</p>}
              <div className="flex items-center gap-2 mt-2">
                <button
                  onClick={() => setStatus(r.id, "resolved")}
                  disabled={updating === r.id}
                  className="text-xs px-2.5 py-1 rounded-lg bg-primary/10 text-primary hover:bg-primary/20 disabled:opacity-50"
                >
                  Resolve
                </button>
                <button
                  onClick={() => setStatus(r.id, "dismissed")}
                  disabled={updating === r.id}
                  className="text-xs px-2.5 py-1 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] disabled:opacity-50"
                >
                  Dismiss
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
