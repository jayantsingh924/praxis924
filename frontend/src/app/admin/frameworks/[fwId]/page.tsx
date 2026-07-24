/*
 * Praxis924 — admin: framework lessons workspace (list-first; setup in a slide-over).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useMemo, useState } from "react"
import { useParams } from "next/navigation"
import { Loader2 } from "lucide-react"
import { useFrameworkLessons } from "./_hooks/useFrameworkLessons"
import { useDataSources } from "./_hooks/useDataSources"
import { FrameworkHeader, computeStats } from "./_components/FrameworkHeader"
import { useDomainTrail } from "../../_hooks/useDomainTrail"
import { LessonToolbar, matchesFilters, LevelFilter, StatusFilter } from "./_components/LessonToolbar"
import { LessonOutline } from "./_components/LessonOutline"
import { ArrangePreviewModal } from "./_components/ArrangePreviewModal"
import { FeedbackRestructureModal } from "./_components/FeedbackRestructureModal"
import { SetupPanel } from "./_components/SetupPanel"
import { LessonPlannerModal } from "./_components/LessonPlannerModal"
import { ArrangeResult } from "../../../../services/admin-service"
import { regenerateBulkWarning } from "../../_lib/regenerate-confirm"

export default function AdminContentListPage() {
  const params = useParams()
  const fwId = params.fwId as string

  const lessons = useFrameworkLessons(fwId)
  const ds = useDataSources(fwId)
  // Breadcrumb source: one request per technology, regardless of tree depth.
  const domains = useDomainTrail(lessons.framework?.technology_id)

  const [setupOpen, setSetupOpen] = useState(false)
  const [search, setSearch] = useState("")
  const [levelFilter, setLevelFilter] = useState<LevelFilter>("all")
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all")
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [arranging, setArranging] = useState(false)
  const [arrangeResult, setArrangeResult] = useState<ArrangeResult | null>(null)
  const [feedbackOpen, setFeedbackOpen] = useState(false)
  const [plannerOpen, setPlannerOpen] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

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
        onOpenSetup={() => setSetupOpen(true)}
      />

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}
      {notice && (
        <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-sm text-emerald-200 flex items-center justify-between gap-3">
          <span>{notice}</span>
          <button onClick={() => setNotice(null)} className="shrink-0 text-emerald-300/70 hover:text-emerald-200">✕</button>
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
            <button
              onClick={() => setSetupOpen(true)}
              className="h-10 px-5 inline-flex items-center gap-2 rounded-lg border border-primary/40 text-on-surface font-bold hover:bg-primary/10 transition-all"
            >
              Setup &amp; sources
            </button>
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
              onPublish={lessons.publishOne}
              onDelete={deleteOne}
              onReorder={lessons.reorder}
              onInsert={lessons.insertAt}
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

      <SetupPanel
        open={setupOpen}
        onClose={() => setSetupOpen(false)}
        fwId={fwId}
        framework={lessons.framework}
        dataSources={ds.dataSources}
        dsUploading={ds.uploading}
        onGenerateSyllabus={lessons.generateSyllabus}
        onUploadDataSource={ds.upload}
        onDeleteDataSource={ds.remove}
        onError={lessons.setError}
      />
    </div>
  )
}
