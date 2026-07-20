/*
 * Praxis924 — admin: a single lesson row with inline generate/publish/delete actions.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import type { ReactNode } from "react"
import Link from "next/link"
import { ChevronRight, Sparkles, RefreshCw, Send, Trash2, Loader2 } from "lucide-react"
import { ContentSummary } from "../../../../../services/admin-service"
import { GenBadge, StatusBadge } from "../../../../../components/badges"
import { regenerateLessonWarning } from "../../../_lib/regenerate-confirm"

export function LessonRow({
  item,
  selected,
  busy,
  position,
  dragHandle,
  dragging,
  onToggleSelect,
  onGenerate,
  onPublish,
  onDelete,
}: {
  item: ContentSummary
  selected: boolean
  busy: boolean
  position?: number
  dragHandle?: ReactNode
  dragging?: boolean
  onToggleSelect: () => void
  onGenerate: () => void
  onPublish: () => void
  onDelete: () => void
}) {
  const generating = item.generation_status === "generating"
  const generated = item.generation_status === "generated"
  const failed = item.generation_status === "failed"
  const published = item.status === "published"

  const GenIcon = generating ? Loader2 : generated || failed ? RefreshCw : Sparkles
  const genTitle = generating ? "Generating…" : failed ? "Retry generation" : generated ? "Regenerate" : "Generate"

  // This icon reaches the same endpoint as the detail page's Generate button,
  // which has always been guarded — the guard was simply never added here, so a
  // published lesson could be regenerated with one stray click from a list.
  const handleGenerate = () => {
    const warning = regenerateLessonWarning(item)
    if (warning && !confirm(warning)) return
    onGenerate()
  }

  return (
    <div
      className={`bg-[#18221d] border rounded-xl p-4 flex items-center flex-wrap gap-3 transition-all ${
        dragging ? "opacity-40" : ""
      } ${selected ? "border-primary/60 bg-[#1d2a23]" : "border-[#3a4a40]/20 hover:border-primary/40"}`}
    >
      {dragHandle}
      {position != null && (
        <span className="text-xs font-mono text-on-surface-variant w-6 text-right shrink-0 tabular-nums">{position}</span>
      )}
      <input
        type="checkbox"
        checked={selected}
        onChange={onToggleSelect}
        className="w-4 h-4 shrink-0 accent-[var(--color-primary,#10c98c)] cursor-pointer"
        aria-label={`Select ${item.title}`}
      />

      <Link href={`/admin/content/${item.id}`} className="min-w-0 flex-1 group">
        <h3 className="font-bold text-on-surface truncate group-hover:text-primary transition-colors">{item.title}</h3>
        <p className="text-xs text-on-surface-variant mt-0.5 truncate">{item.summary || item.slug}</p>
      </Link>

      {/* flex-wrap on the row lets this whole action cluster drop to its own
          line under the title on narrow screens instead of overflowing. */}
      <div className="flex items-center gap-2 shrink-0 w-full sm:w-auto justify-end">
        <span className="text-[10px] uppercase tracking-wider px-2 py-1 rounded bg-[#0f1714] text-on-surface-variant hidden sm:inline">
          {item.level}
        </span>
        <GenBadge status={item.generation_status} />
        <StatusBadge status={item.status} />

        <div className="flex items-center gap-0.5 ml-1">
          <button
            onClick={handleGenerate}
            disabled={busy || generating}
            title={genTitle}
            className="p-2 rounded-lg text-on-surface-variant hover:text-primary hover:bg-primary/10 transition-colors disabled:opacity-40"
          >
            <GenIcon className={`w-4 h-4 ${generating ? "animate-spin" : ""}`} />
          </button>
          <button
            onClick={onPublish}
            disabled={busy || !generated || published}
            title={published ? "Already published" : !generated ? "Generate before publishing" : "Publish"}
            className="p-2 rounded-lg text-on-surface-variant hover:text-emerald-300 hover:bg-emerald-500/10 transition-colors disabled:opacity-40"
          >
            <Send className="w-4 h-4" />
          </button>
          <button
            onClick={onDelete}
            disabled={busy}
            title="Delete lesson"
            className="p-2 rounded-lg text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors disabled:opacity-40"
          >
            {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
          </button>
        </div>

        <Link
          href={`/admin/content/${item.id}`}
          className="p-1 text-on-surface-variant hover:text-primary transition-colors"
          title="Open lesson"
        >
          <ChevronRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  )
}
