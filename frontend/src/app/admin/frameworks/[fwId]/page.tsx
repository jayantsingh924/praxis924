/*
 * Praxis924 — admin: framework lessons workspace (list-first; setup in a slide-over).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useMemo, useState } from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { Loader2 } from "lucide-react"
import { useFrameworkLessons } from "./_hooks/useFrameworkLessons"
import { useDataSources } from "./_hooks/useDataSources"
import { useResearch } from "./_hooks/useResearch"
import { unavailableReason } from "./_lib/research-state"
import { FrameworkHeader, computeStats } from "./_components/FrameworkHeader"
import { useDomainTrail } from "@/domains/curriculum/hooks/useDomainTrail"
import { LessonToolbar, matchesFilters, LevelFilter, StatusFilter } from "./_components/LessonToolbar"
import { LessonOutline } from "./_components/LessonOutline"
import { ArrangePreviewModal } from "./_components/ArrangePreviewModal"
import { FeedbackRestructureModal } from "./_components/FeedbackRestructureModal"
import { LessonPlannerModal } from "./_components/LessonPlannerModal"
import { ArrangeResult } from "@/domains/curriculum/types"
import { regenerateBulkWarning } from "@/domains/curriculum/lib/regenerate-confirm"

export default function AdminContentListPage() {
  const params = useParams()
  const fwId = params.fwId as string

  const lessons = useFrameworkLessons(fwId)
  const ds = useDataSources(fwId)
  // Owned here rather than inside SetupPanel so the lesson-create flow can read the same
  // verdict — the grounding choice it offers must agree with what the setup panel reports.
  const research = useResearch(fwId)
  // Breadcrumb source: one request per technology, regardless of tree depth.
  const domains = useDomainTrail(lessons.framework?.technology_id)

  const [search, setSearch] = useState("")
  const [levelFilter, setLevelFilter] = useState<LevelFilter>("all")
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all")
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [arranging, setArranging] = useState(false)
  const [arrangeResult, setArrangeResult] = useState<ArrangeResult | null>(null)
  const [feedbackOpen, setFeedbackOpen] = useState(false)
  const [plannerOpen, setPlannerOpen] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  // Set when a completed setup action offers a way back into the panel, so the success banner
  // can carry a [View] action instead of making the admin re-find the drawer.
  const [noticeReopen, setNoticeReopen] = useState(false)


  const filtered = useMemo(
    () => lessons.items.filter((i) => matchesFilters(i, search, levelFilter, statusFilter)),
    [lessons.items, search, levelFilter, statusFilter],
  )
  const stats = useMemo(() => computeStats(lessons.items), [lessons.items])
  const itemsById = useMemo(() => new Map(lessons.items.map((i) => [i.id, i])), [lessons.items])
  const error = lessons.error || ds.error

  // Drag-reorder / inline-insert only make sense on the full, unfiltered list.
  const reorderable = search.trim() === "" && levelFilter === "all" && statusFilter === "all"

  const handleArrange = async () => {
    setArranging(true)
    const result = await lessons.arrange()
    setArranging(false)
    if (result) setArrangeResult(result)
  }

  const applyArrange = async () => {
    if (arrangeResult) await lessons.reorder(arrangeResult.order)
    setArrangeResult(null)
  }

  const toggleSelect = (id: string) =>
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })

  const clearSelection = () => setSelected(new Set())

  /** Research-grounded generation for ONE row. Reuses the batch endpoint with a single id
   *  rather than adding a second code path — the endpoint already refuses with a coded reason
   *  when research is unavailable, and reports a skip instead of failing silently. */
  const runRowResearch = async (id: string) => {
    const item = lessons.items.find((i) => i.id === id)
    const warning = item ? regenerateBulkWarning([item]) : null
    if (warning && !confirm(warning)) return
    await lessons.researchGenerateSelected([id])
  }

  /** Research-grounded generation for the selection. Guarded with the SAME confirmation as
   *  bulk generate: it replaces authoring work on published lessons exactly as that does, and
   *  a different grounding source is no reason to drop the warning. */
  const runBulkResearch = async () => {
    const ids = Array.from(selected)
    if (ids.length === 0) return
    const warning = regenerateBulkWarning(lessons.items.filter((i) => selected.has(i.id)))
    if (warning && !confirm(warning)) return
    clearSelection()
    await lessons.researchGenerateSelected(ids)
  }

  const runBulk = async (action: "generate" | "publish" | "delete") => {
    const ids = Array.from(selected)
    if (ids.length === 0) return
    if (action === "delete" && !confirm(`Delete ${ids.length} lesson(s)? This cannot be undone.`)) return
    if (action === "generate") {
      // Guarded here rather than in the toolbar because this is where the
      // selected lessons' statuses are known — the toolbar only has their ids.
      // Selecting ten lessons of which two are published is the case worth
      // naming, and a count of ids alone cannot express it.
      const warning = regenerateBulkWarning(
        lessons.items.filter((i) => selected.has(i.id)),
      )
      if (warning && !confirm(warning)) return
    }
    clearSelection()
    await lessons.runBulk(ids, action)
  }

  // "Generate all" is deliberately NOT guarded: the endpoint filters to
  // pending/failed lessons server-side (admin.py `generate_all`), so it can
  // never overwrite generated content. If that filter is ever widened, guard it
  // here with regenerateBulkWarning the same way bulk generate is.

  const deleteOne = (id: string) => {
    if (!confirm("Delete this lesson? This cannot be undone.")) return
    lessons.deleteOne(id)
  }

  const canGenerateAll = lessons.items.some(
    (i) => i.generation_status === "pending" || i.generation_status === "failed",
  )

  return (
    <div className="space-y-7">
      <FrameworkHeader
        framework={lessons.framework}
        domains={domains}
        stats={stats}
        dataSourceCount={ds.dataSources.length}
        groundingHref={`/admin/frameworks/${fwId}/grounding`}
      />

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}
      {lessons.publishNotice && (
        <div className="rounded-lg bg-amber-500/10 border border-amber-500/25 p-3 text-sm text-amber-200" data-testid="publish-notice">
          {lessons.publishNotice}
        </div>
      )}
      {notice && (
        <div
          data-testid="setup-notice"
          className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-sm text-emerald-200 flex items-center justify-between gap-3"
        >
          <span>{notice}</span>
          <div className="flex items-center gap-2 shrink-0">
            {noticeReopen && (
              <Link
                data-testid="setup-notice-view"
                href={`/admin/frameworks/${fwId}/grounding`}
                className="h-8 px-3 inline-flex items-center rounded-lg border border-emerald-500/30 text-emerald-200 text-xs font-bold hover:bg-emerald-500/15 transition-all"
              >
                View
              </Link>
            )}
            <button
              onClick={() => {
                setNotice(null)
                setNoticeReopen(false)
              }}
              className="text-emerald-300/70 hover:text-emerald-200"
            >
              ✕
            </button>
          </div>
        </div>
      )}

      {lessons.loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="w-6 h-6 animate-spin text-primary" />
        </div>
      ) : lessons.items.length === 0 ? (
        <div className="text-center py-16 space-y-3">
          <p className="text-on-surface-variant text-sm">No lessons yet.</p>
          {/* Primary path for a learning path created by the Curriculum Planner:
              propose the lessons, review, approve. Setup stays available for a
              dataset or a hand-authored lesson. */}
          <div className="flex items-center justify-center gap-2 flex-wrap">
            <button
              onClick={() => setPlannerOpen(true)}
              data-testid="open-lesson-planner-empty"
              className="h-10 px-5 inline-flex items-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all"
            >
              Plan lessons with AI
            </button>
            <Link
              href={`/admin/frameworks/${fwId}/grounding`}
              data-testid="open-grounding-empty"
              className="h-10 px-5 inline-flex items-center gap-2 rounded-lg border border-primary/40 text-on-surface font-bold hover:bg-primary/10 transition-all"
            >
              AI sources
            </Link>
          </div>
        </div>
      ) : (
        <>
          <LessonToolbar
            search={search}
            onSearch={setSearch}
            level={levelFilter}
            onLevel={setLevelFilter}
            status={statusFilter}
            onStatus={setStatusFilter}
            filteredCount={filtered.length}
            totalCount={lessons.items.length}
            selectedIds={Array.from(selected)}
            onBulkResearchGenerate={runBulkResearch}
            researchAvailable={research.verdict.state === "usable"}
            researchReason={unavailableReason(research.verdict)}
            bulkActive={lessons.bulkActive}
            onClearSelection={clearSelection}
            onBulkGenerate={() => runBulk("generate")}
            onBulkPublish={() => runBulk("publish")}
            onBulkDelete={() => runBulk("delete")}
            onGenerateAll={lessons.generateAll}
            canGenerateAll={canGenerateAll}
            onArrange={handleArrange}
            arranging={arranging}
            canArrange={lessons.items.length >= 2}
            onFeedback={() => setFeedbackOpen(true)}
            onPlanLessons={() => setPlannerOpen(true)}
          />

          {!reorderable && lessons.items.length > 1 && (
            <p className="text-xs text-on-surface-variant/70 -mt-1">
              Clear search &amp; filters to drag-reorder or insert chapters.
            </p>
          )}

          {filtered.length > 0 && (
            <label className="flex items-center gap-2 text-xs text-on-surface-variant cursor-pointer select-none w-fit">
              <input
                type="checkbox"
                ref={(el) => {
                  if (el)
                    el.indeterminate =
                      filtered.some((i) => selected.has(i.id)) && !filtered.every((i) => selected.has(i.id))
                }}
                checked={filtered.every((i) => selected.has(i.id))}
                onChange={(e) =>
                  setSelected((prev) => {
                    const n = new Set(prev)
                    filtered.forEach((i) => (e.target.checked ? n.add(i.id) : n.delete(i.id)))
                    return n
                  })
                }
              />
              Select all ({filtered.length})
            </label>
          )}

          {filtered.length === 0 ? (
            <p className="text-on-surface-variant text-sm py-8 text-center">No lessons match your filters.</p>
          ) : (
            <LessonOutline
              items={filtered}
              selected={selected}
              busyIds={lessons.busyIds}
              reorderable={reorderable}
              onToggleSelect={toggleSelect}
              onGenerate={lessons.generateOne}
              onResearchGenerate={runRowResearch}
              onPublish={lessons.publishOne}
              onDelete={deleteOne}
              onReorder={lessons.reorder}
              onInsert={lessons.insertAt}
              researchAvailable={research.verdict.state === "usable"}
              researchVersion={research.verdict.pack?.pinned_version}
              researchReason={unavailableReason(research.verdict)}
            />
          )}
        </>
      )}

      <ArrangePreviewModal
        open={arrangeResult !== null}
        order={arrangeResult?.order || []}
        rationale={arrangeResult?.rationale}
        itemsById={itemsById}
        onApply={applyArrange}
        onClose={() => setArrangeResult(null)}
      />

      <FeedbackRestructureModal
        open={feedbackOpen}
        fwId={fwId}
        onApplied={(message) => {
          setFeedbackOpen(false)
          setNotice(message)
          lessons.reload()
        }}
        onClose={() => setFeedbackOpen(false)}
      />

      {plannerOpen && (
        <LessonPlannerModal
          frameworkId={fwId}
          pathName={lessons.framework?.name || "this learning path"}
          domainName={domains.find((d) => d.id === lessons.framework?.domain_id)?.name}
          existingLessonCount={lessons.items.length}
          onClose={() => setPlannerOpen(false)}
          onApplied={lessons.reload}
        />
      )}

    </div>
  )
}
