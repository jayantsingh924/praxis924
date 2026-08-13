/*
 * Praxis924 — admin: lesson detail (generate, edit sections/exercises, publish).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import { useParams, useRouter } from "next/navigation"
import { Loader2, AlertTriangle, RefreshCw, FileCode2, Wand2, X, ChevronDown } from "lucide-react"
import { useLesson } from "./_hooks/useLesson"
import { LessonHeader } from "./_components/LessonHeader"
import { LessonProgress } from "./_components/LessonProgress"
import { SectionCard } from "./_components/SectionCard"
import { ExercisesSection } from "./_components/ExercisesSection"
import { ChallengesSection } from "./_components/ChallengesSection"
import { CitationsPanel } from "./_components/CitationsPanel"
import { GroundingPanel } from "./_components/GroundingPanel"
import { ResearchAction } from "./_components/ResearchAction"
import { IssueReportsPanel } from "./_components/IssueReportsPanel"
import { RunHistory } from "./_components/RunHistory"
import { LessonHealth } from "./_components/LessonHealth"
import { Workspace } from "./_components/Workspace"

const sectionAnchor = (id: string) => `section-${id}`
const EXERCISES_ANCHOR = "exercises"
const CHALLENGES_ANCHOR = "challenges"
const CITATIONS_ANCHOR = "citations"
const ISSUE_REPORTS_ANCHOR = "issue-reports"

export default function AdminLessonDetailPage() {
  const router = useRouter()
  const params = useParams()
  const contentId = params.contentId as string

  const lessonState = useLesson(contentId)
  const { lesson, runs, reviewRuns, provenance, research, researchError, loading, error, busy } = lessonState
  const [showSource, setShowSource] = useState(false)
  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [additionalOpen, setAdditionalOpen] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [reviseAllOpen, setReviseAllOpen] = useState(false)
  const [reviseAllInstruction, setReviseAllInstruction] = useState("")

  const handleFillGaps = async () => {
    setNotice(null)
    const msg = await lessonState.fillGaps()
    if (msg) setNotice(msg)
  }

  const handleReviseAll = async () => {
    const instr = reviseAllInstruction.trim()
    if (!instr) return
    setNotice(null)
    const msg = await lessonState.reviseLesson(instr)
    if (msg) {
      setNotice(msg)
      setReviseAllInstruction("")
      setReviseAllOpen(false)
    }
  }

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
        groundingMode={provenance?.mode}
        busy={busy}
        onGenerate={() => lessonState.generate(false)}
        onFillGaps={handleFillGaps}
        onPublish={lessonState.publish}
        onDelete={handleDelete}
        onSaveMeta={lessonState.updateMeta}
      />

      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_200px] lg:gap-8 mt-6">
        <div className="space-y-6 min-w-0">
          {/* Grounding provenance — first thing in the column, because "was a research pack
              used?" was previously unanswerable from this page without reading the prose. */}
          <GroundingPanel prov={provenance} />
          {/* The research ACTION, distinct from the grounding panel above it: the panel says how
              this lesson was made, this says what can be done next. Never a dead end — when no
              pack exists it links to that Learning Path's research setup. */}
          <ResearchAction
            research={research}
            researchError={researchError}
            alreadyGrounded={provenance?.mode === "research"}
            frameworkId={lesson.framework_id}
            busy={busy}
            onResearchGenerate={() => lessonState.generate(true)}
          />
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
                  onClick={() => lessonState.generate(false)}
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

          {/* Sections */}
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-3 flex-wrap">
              <h2 className="text-lg font-bold text-on-surface">Sections</h2>
              {lesson.sections.length > 0 && !generating && (
                <button
                  onClick={() => setReviseAllOpen((o) => !o)}
                  disabled={busy === "revise"}
                  className={`inline-flex items-center gap-1.5 text-xs font-bold px-3 h-8 rounded-lg border transition-all disabled:opacity-60 ${
                    reviseAllOpen
                      ? "border-primary/50 text-primary bg-primary/10"
                      : "border-[#3a4a40]/30 text-on-surface-variant hover:text-primary hover:border-primary/40"
                  }`}
                  title="Rewrite every section with one instruction"
                >
                  <Wand2 className="w-3.5 h-3.5" /> Revise all with AI
                </button>
              )}
            </div>

            {reviseAllOpen && (
              <div className="rounded-xl border border-primary/30 bg-primary/5 p-4 space-y-2">
                <div className="flex items-start gap-2">
                  <Wand2 className="w-4 h-4 text-primary shrink-0 mt-2.5" />
                  <textarea
                    value={reviseAllInstruction}
                    onChange={(e) => setReviseAllInstruction(e.target.value)}
                    placeholder='One instruction applied to every section, or paste feedback from another review tool — e.g. "make the tone more practical, add code where relevant"'
                    disabled={busy === "revise"}
                    rows={Math.min(14, Math.max(2, reviseAllInstruction.split("\n").length + 1))}
                    className="flex-1 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary disabled:opacity-60 resize-y"
                  />
                  <div className="flex flex-col gap-2 shrink-0">
                    <button
                      onClick={handleReviseAll}
                      disabled={busy === "revise" || !reviseAllInstruction.trim()}
                      className="h-10 px-4 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
                    >
                      {busy === "revise" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
                      {busy === "revise" ? "Revising…" : "Revise lesson"}
                    </button>
                    <button
                      onClick={() => setReviseAllOpen(false)}
                      disabled={busy === "revise"}
                      className="h-10 w-10 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:bg-[#233029] transition-colors disabled:opacity-50 self-center"
                      title="Close"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <p className="text-[11px] text-on-surface-variant pl-6">
                  Rewrites all {lesson.sections.length} generated sections one by one (can take a minute). Sections already revised are kept even if a later one fails.
                </p>
              </div>
            )}

            {busy === "revise" && (
              <div className="rounded-lg bg-sky-500/10 border border-sky-500/20 p-3 text-sm text-sky-200 flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                AI is revising the lesson section by section…
              </div>
            )}

            {lesson.sections.length === 0 ? (
              <p className="text-sm text-on-surface-variant">No sections yet. Click <strong>Generate with AI</strong> to produce the lesson.</p>
            ) : (
              lesson.sections.map((s) => (
                <SectionCard
                  key={s.id}
                  section={s}
                  anchorId={sectionAnchor(s.id)}
                  onSave={lessonState.saveSection}
                  onRevise={lessonState.reviseSection}
                />
              ))
            )}
          </div>


          {/* Learner-flagged content issues — actionable author work, stays with Verify. */}
          <IssueReportsPanel anchorId={ISSUE_REPORTS_ANCHOR} contentId={lesson.id} />

          {/* The author's workspace: AI drafts awaiting review, and the version history
              every AI action writes to. Sits with Verify because it is the same job —
              findings fix the lesson forward, drafts and history keep it safe. */}
          <Workspace
            contentId={lesson.id}
            liveSections={lesson.sections}
            onChanged={lessonState.reload}
          />

          {/* ===== VERIFY — surfaced right after content so findings are fixed
               in-context (design D2), before exercises/challenges. Advisory only. ===== */}
          {lesson.sections.length > 0 && (
            <LessonHealth
              lesson={lesson}
              reviewRuns={reviewRuns}
              busyReview={busy === "review"}
              onRunReview={lessonState.runReview}
              onSetStatus={lessonState.setReviewRunStatus}
              onAcceptFix={lessonState.saveSection}
            />
          )}


          {/* ===== PRACTICE — exercises + challenges. ===== */}
          {(lesson.exercises.length > 0 || lesson.sections.length > 0) && (
            <ExercisesSection
              anchorId={EXERCISES_ANCHOR}
              exercises={lesson.exercises}
              onAdd={lessonState.addExercise}
              onSave={lessonState.saveExercise}
              onRevise={lessonState.reviseExercise}
              onDelete={lessonState.removeExercise}
              onReorder={lessonState.reorderExercises}
            />
          )}

          {/* Additional Learning — coding challenges, collapsed by default (authors
              rarely edit them; the section lazy-loads only when expanded). */}
          {lesson.sections.length > 0 && (
            <section className="space-y-4">
              <button
                onClick={() => setAdditionalOpen((o) => !o)}
                className="flex items-center gap-2 text-lg font-bold text-on-surface hover:text-primary transition-colors"
              >
                <ChevronDown className={`w-4 h-4 transition-transform ${additionalOpen ? "" : "-rotate-90"}`} />
                Additional Learning
              </button>
              {additionalOpen && <ChallengesSection anchorId={CHALLENGES_ANCHOR} contentId={lesson.id} />}
            </section>
          )}

          {/* ===== ADVANCED / DETAILS — provenance + debugging surfaces (citations,
               raw YAML, generation run history), collapsed so the default view
               stays authoring-first. ===== */}
          <section className="space-y-3">
            <button
              onClick={() => setAdvancedOpen((o) => !o)}
              className="flex items-center gap-2 text-sm font-bold text-on-surface-variant hover:text-on-surface transition-colors"
            >
              <ChevronDown className={`w-4 h-4 transition-transform ${advancedOpen ? "" : "-rotate-90"}`} />
              Advanced / Details
            </button>
            {advancedOpen && (
              <div className="space-y-3">
                {/* Source citations (RAG grounding provenance) */}
                <CitationsPanel anchorId={CITATIONS_ANCHOR} citations={lesson.citations} />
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
              </div>
            )}
          </section>
        </div>

        <LessonProgress lesson={lesson} reviewRuns={reviewRuns} />
      </div>
    </div>
  )
}
