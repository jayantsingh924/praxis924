/*
 * Praxis924 — admin: "generation just finished" toast (design D4).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Distinct from the Draft card in `Workspace`: that one is PERSISTENT (shows as long as a
 * draft exists, even across reloads); this one is TRANSIENT — it fires exactly once, on the
 * observed `generating -> generated` transition, and is meant to answer "what just happened?"
 * at the moment it happens. Dismissing this never affects the persistent card below it.
 */
"use client"

import { CheckCircle2, X, ArrowRight } from "lucide-react"
import { CompletionNotice } from "../_hooks/useLesson"

export function CompletionToast({
  notice, onDismiss,
}: {
  notice: CompletionNotice
  onDismiss: () => void
}) {
  const scrollToWorkspace = () => {
    document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth", block: "start" })
    onDismiss()
  }

  const title =
    notice.kind === "draft"
      ? notice.researchGrounded
        ? "Research draft generated successfully"
        : "Draft generated successfully"
      : notice.researchGrounded
        ? "Research-grounded lesson generated successfully"
        : "Lesson generated successfully"

  return (
    <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-sm text-emerald-200 flex items-start gap-2 flex-wrap">
      <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0" />
      <div className="flex-1 min-w-0">
        <p className="font-semibold text-emerald-100">{title}</p>
        <p className="mt-0.5 text-emerald-200/90">
          {notice.sections} section{notice.sections === 1 ? "" : "s"} · {notice.exercises} exercise
          {notice.exercises === 1 ? "" : "s"}
          {notice.citations > 0 && ` · ${notice.citations} source${notice.citations === 1 ? "" : "s"}`}
        </p>
        {notice.kind === "draft" && (
          <p className="mt-0.5 text-emerald-200/70">Live lesson unchanged.</p>
        )}
      </div>
      <div className="flex items-center gap-1.5 shrink-0">
        {notice.kind === "draft" && (
          <button
            onClick={scrollToWorkspace}
            className="h-7 px-2.5 inline-flex items-center gap-1 rounded-md bg-emerald-500/20 text-emerald-100 text-xs font-bold hover:bg-emerald-500/30 transition-colors"
          >
            Review draft <ArrowRight className="w-3.5 h-3.5" />
          </button>
        )}
        <button
          onClick={onDismiss}
          className="h-7 w-7 inline-flex items-center justify-center rounded-md text-emerald-300/70 hover:text-emerald-100 hover:bg-emerald-500/10 transition-colors"
          title="Dismiss"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  )
}
