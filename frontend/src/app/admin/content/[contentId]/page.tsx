/*
 * Praxis924 — admin: lesson detail (generate, edit sections/exercises, publish).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useMemo, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import { Loader2, AlertTriangle, RefreshCw, FileCode2 } from "lucide-react"
import { SECTION_LABELS } from "../../../../services/admin-service"
import { useLesson } from "./_hooks/useLesson"
import { LessonHeader } from "./_components/LessonHeader"
import { LessonToc, TocEntry } from "./_components/LessonToc"
import { SectionCard } from "./_components/SectionCard"
import { ExercisesSection } from "./_components/ExercisesSection"
import { CitationsPanel } from "./_components/CitationsPanel"
import { RunHistory } from "./_components/RunHistory"

const sectionAnchor = (id: string) => `section-${id}`
const EXERCISES_ANCHOR = "exercises"
const CITATIONS_ANCHOR = "citations"

export default function AdminLessonDetailPage() {
  const router = useRouter()
  const params = useParams()
  const contentId = params.contentId as string

  const lessonState = useLesson(contentId)
  const { lesson, runs, loading, error, busy } = lessonState
  const [showSource, setShowSource] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  const handleFillGaps = async () => {
    setNotice(null)
    const msg = await lessonState.fillGaps()
    if (msg) setNotice(msg)
  }

  const tocEntries = useMemo<TocEntry[]>(() => {
    if (!lesson) return []
    const entries: TocEntry[] = lesson.sections.map((s) => ({
      id: sectionAnchor(s.id),
      label: SECTION_LABELS[s.section_type] || s.section_type,
    }))
    if (lesson.exercises.length > 0) entries.push({ id: EXERCISES_ANCHOR, label: `Exercises (${lesson.exercises.length})` })
    if (lesson.citations.length > 0) entries.push({ id: CITATIONS_ANCHOR, label: `Sources (${lesson.citations.length})` })
    return entries
  }, [lesson])

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  if (!lesson) return <p className="text-red-400 text-sm">{error || "Lesson not found"}</p>

  const generating = lesson.generation_status === "generating"
  const failed = lesson.generation_status === "failed"
  const latestError = runs[0]?.error || lesson.generation_error

  const handleDelete = async () => {
    if (!confirm("Delete this lesson? This cannot be undone.")) return
    const fwId = await lessonState.remove()
    if (fwId) router.push(`/admin/frameworks/${fwId}`) // null = failure; error banner shows, stay put
  }

  return (
    <div>
      <LessonHeader
        lesson={lesson}
        busy={busy}
        onGenerate={lessonState.generate}
        onFillGaps={handleFillGaps}
        onPublish={lessonState.publish}
        onDelete={handleDelete}
        onSaveMeta={lessonState.updateMeta}
      />

      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_200px] lg:gap-8 mt-6">
        <div className="space-y-6 min-w-0">
          {generating && (
            <div className="rounded-lg bg-sky-500/10 border border-sky-500/20 p-3 text-sm text-sky-200 flex items-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin" />
              AI is generating sections (with a review loop) and exercises. This can take 1–2 minutes…
            </div>
          )}
          {failed && (
            <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm">
              <div className="flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 text-red-300 mt-0.5 shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-red-200 font-medium">Generation failed{runs[0] ? ` (attempt ${runs[0].attempt})` : ""}</p>
                  <p className="text-red-300/90 mt-1 break-words">{latestError || "The generation workflow did not complete."}</p>
                  <p className="text-red-300/60 text-xs mt-1.5">Retrying starts a fresh durable run and replaces any partial output.</p>
                </div>
                <button
                  onClick={lessonState.generate}
                  disabled={busy !== null}
                  className="shrink-0 inline-flex items-center gap-1.5 px-3 h-8 rounded-lg bg-red-500/20 text-red-200 text-xs font-bold hover:bg-red-500/30 transition-all disabled:opacity-60"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> Retry
                </button>
              </div>
            </div>
          )}
          {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}
          {notice && (
            <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-sm text-emerald-200 flex items-center justify-between gap-3">
              <span>{notice}</span>
              <button onClick={() => setNotice(null)} className="shrink-0 text-emerald-300/70 hover:text-emerald-200">✕</button>
            </div>
          )}

          {/* Raw source + run history toggles */}
          <div className="flex items-center gap-4 flex-wrap">
            <button onClick={() => setShowSource((s) => !s)} className="inline-flex items-center gap-2 text-xs text-on-surface-variant hover:text-on-surface">
              <FileCode2 className="w-4 h-4" /> {showSource ? "Hide" : "Show"} raw source (YAML)
            </button>
            <RunHistory runs={runs} />
          </div>
          {showSource && (
            <pre className="p-4 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl text-xs font-mono text-on-surface-variant whitespace-pre-wrap overflow-auto max-h-72">
              {lesson.raw_content || "—"}
            </pre>
          )}

          {/* Sections */}
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-on-surface">Sections</h2>
            {lesson.sections.length === 0 ? (
              <p className="text-sm text-on-surface-variant">No sections yet. Click <strong>Generate with AI</strong> to produce the lesson.</p>
            ) : (
              lesson.sections.map((s) => (
                <SectionCard key={s.id} section={s} anchorId={sectionAnchor(s.id)} onSave={lessonState.saveSection} />
              ))
            )}
          </div>

          {/* Exercises (editable) */}
          {(lesson.exercises.length > 0 || lesson.sections.length > 0) && (
            <ExercisesSection
              anchorId={EXERCISES_ANCHOR}
              exercises={lesson.exercises}
              onAdd={lessonState.addExercise}
              onSave={lessonState.saveExercise}
              onDelete={lessonState.removeExercise}
              onReorder={lessonState.reorderExercises}
            />
          )}

          {/* Source citations (RAG grounding provenance) */}
          <CitationsPanel anchorId={CITATIONS_ANCHOR} citations={lesson.citations} />
        </div>

        <LessonToc entries={tocEntries} />
      </div>
    </div>
  )
}
