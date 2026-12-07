/*
 * Praxis924 — admin: a single lesson row with inline generate/publish/delete actions.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import type { ReactNode } from "react"
import Link from "next/link"
import { ChevronRight, Sparkles, RefreshCw, Send, Trash2, Loader2, BrainCircuit, PenLine } from "lucide-react"
import { ContentSummary } from "@/domains/curriculum/types"
import { GenBadge, StatusBadge } from "@/domains/curriculum/components/badges"
import { regenerateLessonWarning } from "@/domains/curriculum/lib/regenerate-confirm"

export function LessonRow({
  item,
  selected,
  busy,
  position,
  dragHandle,
  dragging,
  onToggleSelect,
  onGenerate,
  onResearchGenerate,
  researchAvailable = false,
  researchReason,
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
  /** Research-grounded generation for this one lesson. Omitted => the action is not rendered. */
  onResearchGenerate?: () => void
  researchAvailable?: boolean
  /** Why research is unavailable. Shown as the disabled button's tooltip, so the row explains
   *  itself instead of offering a greyed control with no reason — the same dead end the lesson
   *  detail page had. */
  researchReason?: string | null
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

  // Same guard as standard generation: research grounding changes nothing about the fact that
  // a regeneration replaces authoring work on a published lesson.
  const handleResearchGenerate = () => {
    if (!onResearchGenerate) return
    const warning = regenerateLessonWarning(item)
    if (warning && !confirm(warning)) return
    onResearchGenerate()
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
        {/* Same violet/amber color language as the lesson detail page's GroundingPanel /
            DraftReadyBanner — an admin who has learned those colors there recognizes them
            instantly here, scanning 100+ lessons without opening each one (D1). */}
        {item.research_grounded && (
          <span
            title="This lesson's live content carries a research citation"
            className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-1 rounded text-violet-300 bg-violet-500/15"
          >
            <BrainCircuit className="w-3 h-3" /> <span className="hidden sm:inline">Research grounded</span>
          </span>
        )}
        {item.has_draft && (
          <span
            title="An unpublished AI draft is waiting for review"
            className="inline-flex items-center gap-1 text-[10px] uppercase tracking-wider px-2 py-1 rounded text-amber-300 bg-amber-500/15"
          >
            <PenLine className="w-3 h-3" /> <span className="hidden sm:inline">Draft pending</span>
          </span>
        )}

        <div className="flex items-center gap-0.5 ml-1">
          <button
            onClick={handleGenerate}
            disabled={busy || generating}
            title={genTitle}
            className="p-2 rounded-lg text-on-surface-variant hover:text-primary hover:bg-primary/10 transition-colors disabled:opacity-40"
          >
            <GenIcon className={`w-4 h-4 ${generating ? "animate-spin" : ""}`} />
          </button>
          {onResearchGenerate && (
            <button
              onClick={handleResearchGenerate}
              disabled={busy || generating || !researchAvailable}
              data-testid="row-research-generate"
              title={
                researchAvailable
                  ? "Research & Generate — ground this lesson in this path's research pack"
                  : researchReason || "Research grounding is not available for this path"
              }
              className="h-9 w-9 inline-flex items-center justify-center rounded-lg text-violet-300 hover:bg-violet-500/15 transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <BrainCircuit className="w-4 h-4" />
            </button>
          )}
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
