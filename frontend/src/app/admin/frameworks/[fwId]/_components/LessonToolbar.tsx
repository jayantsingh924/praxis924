/*
 * Praxis924 — admin: lesson list toolbar (search, level/status filters, bulk bar).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Search, Sparkles, Send, Trash2, X, Loader2, Wand2, ClipboardCheck, ListPlus, BrainCircuit } from "lucide-react"
import { ContentSummary } from "../../../../../services/admin-service"

export type LevelFilter = "all" | "basic" | "intermediate" | "advanced"
export type StatusFilter = "all" | "pending" | "generating" | "generated" | "failed" | "published" | "draft"

export const matchesFilters = (
  item: ContentSummary,
  search: string,
  level: LevelFilter,
  status: StatusFilter,
): boolean => {
  const q = search.trim().toLowerCase()
  if (q) {
    const hay = `${item.title} ${item.topic || ""} ${item.slug}`.toLowerCase()
    if (!hay.includes(q)) return false
  }
  if (level !== "all" && item.level !== level) return false
  if (status === "all") return true
  if (status === "published") return item.status === "published"
  if (status === "draft") return item.status === "draft"
  return item.generation_status === status
}

const inputCls =
  "h-10 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"

export function LessonToolbar({
  search,
  onSearch,
  level,
  onLevel,
  status,
  onStatus,
  filteredCount,
  totalCount,
  selectedIds,
  bulkActive,
  onClearSelection,
  onBulkGenerate,
  onBulkResearchGenerate,
  researchAvailable = false,
  researchReason,
  onBulkPublish,
  onBulkDelete,
  onGenerateAll,
  canGenerateAll,
  onArrange,
  arranging,
  canArrange,
  onFeedback,
  onPlanLessons,
}: {
  search: string
  onSearch: (v: string) => void
  level: LevelFilter
  onLevel: (v: LevelFilter) => void
  status: StatusFilter
  onStatus: (v: StatusFilter) => void
  filteredCount: number
  totalCount: number
  selectedIds: string[]
  bulkActive: boolean
  onClearSelection: () => void
  onBulkGenerate: () => void
  /** Research-grounded generation for the selection. Omitted => the action is not rendered. */
  onBulkResearchGenerate?: () => void
  researchAvailable?: boolean
  /** Why research is unavailable, so the disabled state explains itself instead of just
   *  being greyed out — a greyed button with no reason is the dead end this change removes. */
  researchReason?: string | null
  onBulkPublish: () => void
  onBulkDelete: () => void
  onGenerateAll: () => void
  canGenerateAll: boolean
  onArrange: () => void
  arranging: boolean
  canArrange: boolean
  onFeedback?: () => void
  onPlanLessons?: () => void
}) {
  const selectionMode = selectedIds.length > 0

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 flex-wrap">
        <div className="relative flex-1 min-w-[180px]">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant" />
          <input
            value={search}
            onChange={(e) => onSearch(e.target.value)}
            placeholder="Search lessons…"
            className={`${inputCls} w-full pl-9`}
          />
        </div>
        <select value={level} onChange={(e) => onLevel(e.target.value as LevelFilter)} className={inputCls}>
          <option value="all">All levels</option>
          <option value="basic">Basic</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <select value={status} onChange={(e) => onStatus(e.target.value as StatusFilter)} className={inputCls}>
          <option value="all">All statuses</option>
          <option value="pending">Pending</option>
          <option value="generating">Generating</option>
          <option value="generated">Generated</option>
          <option value="failed">Failed</option>
          <option value="published">Published</option>
          <option value="draft">Draft</option>
        </select>
        {onPlanLessons && (
          <button
            onClick={onPlanLessons}
            data-testid="open-lesson-planner"
            title="Propose the lessons this learning path needs — you review and approve before anything is created"
            className="h-10 px-4 inline-flex items-center gap-2 rounded-lg border border-primary/40 text-on-surface text-sm font-bold hover:bg-primary/10 transition-all"
          >
            <ListPlus className="w-4 h-4" />
            <span className="hidden sm:inline">Plan lessons</span>
          </button>
        )}
        {canArrange && (
          <button
            onClick={onArrange}
            disabled={arranging}
            title="Let AI reorder the existing lessons into the best teaching sequence"
            className="h-10 px-4 inline-flex items-center gap-2 rounded-lg border border-primary/40 text-on-surface text-sm font-bold hover:bg-primary/10 transition-all disabled:opacity-60"
          >
            {arranging ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
            {arranging ? "Arranging…" : "Arrange with AI"}
          </button>
        )}
        {onFeedback && (
          <button
            onClick={onFeedback}
            title="Paste reviewer feedback (e.g. from another AI) and restructure the whole syllabus around it"
            className="h-10 px-4 inline-flex items-center gap-2 rounded-lg border border-primary/40 text-on-surface text-sm font-bold hover:bg-primary/10 transition-all"
          >
            <ClipboardCheck className="w-4 h-4" /> Apply feedback
          </button>
        )}
        {canGenerateAll && (
          <button
            onClick={onGenerateAll}
            disabled={bulkActive}
            className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-60"
          >
            {bulkActive ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {bulkActive ? "Generating all…" : "Generate all"}
          </button>
        )}
      </div>

      <div className="flex items-center justify-between gap-2 flex-wrap min-h-[24px]">
        <p className="text-xs text-on-surface-variant">
          Showing {filteredCount} of {totalCount}
        </p>
      </div>

      {/* Bulk action bar */}
      {selectionMode && (
        <div className="flex items-center gap-2 flex-wrap bg-primary/10 border border-primary/30 rounded-lg px-3 py-2">
          <span className="text-sm font-medium text-on-surface">{selectedIds.length} selected</span>
          <div className="flex items-center gap-1.5 ml-auto flex-wrap">
            <button
              onClick={onBulkGenerate}
              className="h-8 px-3 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold hover:bg-primary transition-all"
            >
              <Sparkles className="w-3.5 h-3.5" /> Generate
            </button>
            {onBulkResearchGenerate && (
              <button
                onClick={onBulkResearchGenerate}
                data-testid="bulk-research-generate"
                disabled={!researchAvailable}
                title={
                  researchAvailable
                    ? "Generate the selected lessons from this path's research pack. Each lesson retrieves its own evidence; no external fetches."
                    : researchReason || "Research grounding is not available for this path"
                }
                className="h-8 px-3 inline-flex items-center gap-1.5 rounded-lg bg-violet-500/20 text-violet-100 border border-violet-500/30 text-xs font-bold hover:bg-violet-500/30 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <BrainCircuit className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Research &amp; Generate</span>
                <span className="sm:hidden">Research</span>
              </button>
            )}
            <button
              onClick={onBulkPublish}
              className="h-8 px-3 inline-flex items-center gap-1.5 rounded-lg bg-emerald-600/80 text-white text-xs font-bold hover:bg-emerald-600 transition-all"
            >
              <Send className="w-3.5 h-3.5" /> Publish
            </button>
            <button
              onClick={onBulkDelete}
              className="h-8 px-3 inline-flex items-center gap-1.5 rounded-lg bg-red-500/20 text-red-200 text-xs font-bold hover:bg-red-500/30 transition-all"
            >
              <Trash2 className="w-3.5 h-3.5" /> Delete
            </button>
            <button
              onClick={onClearSelection}
              className="h-8 w-8 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
              title="Clear selection"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
