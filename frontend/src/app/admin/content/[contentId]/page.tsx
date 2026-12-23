/*
 * Praxis924 — admin: lesson detail (generate, edit sections/exercises, publish).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Layout (2026-08-16, fourth pass — pure placement, the information architecture from the
 * second/third passes is unchanged). MAIN column: Draft/Version history, Sections, Exercises,
 * Additional Learning, Advanced/Details. SIDEBAR: Generation status, Health, Research — the
 * three "ambient status" facts that don't need the width of the main column, using what was
 * previously wasted horizontal space instead of vertical space in the main flow. Each of
 * Research/Draft/Health/Generation still has exactly ONE home on the page — only Generation's
 * home moved (main flow -> sidebar, and it's now always present but quiet when idle, matching
 * "don't clutter the MAIN CONTENT with idle generation details" without hiding it entirely).
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import {
  Loader2, FileCode2, Wand2, X, ChevronDown, ArrowRight, AlertTriangle, Square, RefreshCw,
} from "lucide-react"
import { useLesson } from "./_hooks/useLesson"
import { LessonHeader } from "./_components/LessonHeader"
import { SectionCard } from "./_components/SectionCard"
import { ExercisesSection } from "./_components/ExercisesSection"
import { ChallengesSection } from "./_components/ChallengesSection"
import { CitationsPanel } from "./_components/CitationsPanel"
import { GroundingPanel } from "./_components/GroundingPanel"
import { TranslationPanel } from "./_components/TranslationPanel"
import { ResearchAction } from "./_components/ResearchAction"
import { IssueReportsPanel } from "./_components/IssueReportsPanel"
import { RunHistory } from "./_components/RunHistory"
import { LessonHealth } from "./_components/LessonHealth"
import { Workspace } from "./_components/Workspace"
import { CompletionToast } from "./_components/CompletionToast"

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
  const {
    lesson, runs, reviewRuns, provenance, draftRevision, research, researchError, loading, error, busy,
    cancelRequested, completionNotice, publishNotice,
  } = lessonState
  const [showSource, setShowSource] = useState(false)
  const [advancedOpen, setAdvancedOpen] = useState(false)
  // Sections + Additional Learning open by default: they are what an author lands on the
  // page to read. Exercises stay collapsed (10 items) and Advanced stays collapsed.
  const [additionalOpen, setAdditionalOpen] = useState(true)
  const [notice, setNotice] = useState<string | null>(null)
  const [reviseAllOpen, setReviseAllOpen] = useState(false)
  const [reviseAllInstruction, setReviseAllInstruction] = useState("")
  const [sectionsOpen, setSectionsOpen] = useState(true)
  const [exercisesOpen, setExercisesOpen] = useState(false)
  useEffect(() => {
    if (typeof window === "undefined") return
    const hash = window.location.hash
    let target: string | null = null
    if (/^#section-/.test(hash)) { setSectionsOpen(true); target = hash.slice(1) }
    if (hash === `#${EXERCISES_ANCHOR}`) { setExercisesOpen(true); target = EXERCISES_ANCHOR }
    if (!target) return
    const id = target
    const t = setTimeout(() => {
      document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" })
    }, 50)
    return () => clearTimeout(t)
  }, [])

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
  const generationPhase = lessonState.generationPhase
  const hasDraft = !!provenance?.draft_pending
  const latestRun = runs[0] ?? null
  const cancelled = failed && !!latestRun?.was_cancelled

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
        hasDraft={hasDraft}
        draftRevisionId={draftRevision?.id}
        cancelRequested={cancelRequested}
        busy={busy}
        onGenerate={() => lessonState.generate(false)}
        onCancelGeneration={() => lessonState.cancelGeneration()}
        onFillGaps={handleFillGaps}
        onPublish={lessonState.publish}
        onDelete={handleDelete}
        onSaveMeta={lessonState.updateMeta}
      />

      <div className="max-w-6xl mx-auto mt-3 lg:grid lg:grid-cols-[minmax(0,1fr)_300px] lg:gap-6 lg:items-start">
      <div className="space-y-4 min-w-0">
        {/* Transient — fires once on the observed generating -> generated transition. */}
        {completionNotice && (
          <CompletionToast notice={completionNotice} onDismiss={lessonState.dismissCompletionNotice} />
        )}
        {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}
        {publishNotice && (
          <div className="rounded-lg bg-amber-500/10 border border-amber-500/25 p-3 text-sm text-amber-200" data-testid="publish-notice">
            {publishNotice}
          </div>
        )}
        {notice && (
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-3 text-sm text-emerald-200 flex items-center justify-between gap-3">
            <span>{notice}</span>
            <button onClick={() => setNotice(null)} className="shrink-0 text-emerald-300/70 hover:text-emerald-200">✕</button>
          </div>
        )}

        {/* ===== IS THERE A NEW DRAFT? — one flat card, own History disclosure inside. ===== */}
        <Workspace
          contentId={lesson.id}
          liveSections={lesson.sections}
          onChanged={lessonState.reload}
          lessonPublished={lesson.status === "published"}
          draftRevisionId={draftRevision?.id}
          draftCitationCount={provenance?.draft_citation_count ?? 0}
          draftResearchCitationCount={provenance?.draft_research_citation_count ?? 0}
        />

        {/* ===== NEXT STEP — only for the one genuinely non-obvious decision. Every other
             state's action is already the header's own primary button (or the sidebar's own
             Cancel/Retry), so repeating it here would be the same duplication problem the
             earlier passes removed. ===== */}
        {hasDraft && (
          <div className="rounded-lg border border-primary/25 bg-primary/[0.04] px-3 py-2.5 flex items-center gap-3 flex-wrap">
            <p className="text-sm text-on-surface">Review the draft before publishing.</p>
            <a
              href="#workspace"
              onClick={(e) => { e.preventDefault(); document.getElementById("workspace")?.scrollIntoView({ behavior: "smooth", block: "start" }) }}
              className="ml-auto inline-flex items-center gap-1.5 text-xs font-bold h-8 px-3 rounded-lg bg-primary-container text-on-primary-container hover:bg-primary transition-all"
            >
              Review Draft <ArrowRight className="w-3.5 h-3.5" />
            </a>
          </div>
        )}

        {/* Sections — collapsed by default once generated; the empty state always stays
            visible so a first-time author isn't hiding "Generate" behind a disclosure. */}
        <div className="space-y-4">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            {lesson.sections.length > 0 ? (
              <button
                onClick={() => setSectionsOpen((o) => !o)}
                className="flex items-center gap-2 text-lg font-bold text-on-surface hover:text-primary transition-colors"
                aria-expanded={sectionsOpen}
              >
                <ChevronDown className={`w-4 h-4 transition-transform ${sectionsOpen ? "" : "-rotate-90"}`} />
                Sections <span className="text-sm font-normal text-on-surface-variant">· {lesson.sections.length}</span>
              </button>
            ) : (
              <h2 className="text-lg font-bold text-on-surface">Sections</h2>
            )}
            {lesson.sections.length > 0 && !generating && sectionsOpen && (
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

          {sectionsOpen && reviseAllOpen && (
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
            <p className="text-sm text-on-surface-variant">No sections yet. Click <strong>Generate</strong> to produce the lesson.</p>
          ) : (
            sectionsOpen && lesson.sections.map((s) => (
              <SectionCard
                key={s.id}
                section={s}
                anchorId={sectionAnchor(s.id)}
                onSave={lessonState.saveSection}
                onRevise={lessonState.reviseSection}
                defaultExpanded={s.section_type === "main_explanation"}
              />
            ))
          )}
        </div>

        {/* Learner-flagged content issues — actionable author work, stays near Sections. */}
        <IssueReportsPanel anchorId={ISSUE_REPORTS_ANCHOR} contentId={lesson.id} />

        {/* Exercises — same collapse treatment as Sections. */}
        {(lesson.exercises.length > 0 || lesson.sections.length > 0) && (
          <div className="space-y-4">
            <button
              onClick={() => setExercisesOpen((o) => !o)}
              className="flex items-center gap-2 text-lg font-bold text-on-surface hover:text-primary transition-colors"
              aria-expanded={exercisesOpen}
            >
              <ChevronDown className={`w-4 h-4 transition-transform ${exercisesOpen ? "" : "-rotate-90"}`} />
              Exercises <span className="text-sm font-normal text-on-surface-variant">· {lesson.exercises.length}</span>
            </button>
            {exercisesOpen && (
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
          </div>
        )}

        {/* Additional Learning — coding challenges, collapsed by default. */}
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

      </div>

      {/* ===== SIDEBAR — Generation status (conditional), Health, Research. These don't
           need the main column's width; using the space that used to sit empty next to a
           single centered column instead of adding vertical length to the main flow. Each
           still has exactly ONE home on the page — Generation's home moved here (previously
           an inline line in the main flow); it never appears twice. ===== */}
      {/* Sticky + own scroll: the sidebar now carries expandable content (citations, raw
          YAML) that can exceed the viewport, and a sticky block taller than the screen can
          never be scrolled to its end. */}
      <div className="space-y-4 mt-4 lg:mt-0 lg:sticky lg:top-32 lg:self-start lg:max-h-[calc(100vh-9rem)] lg:overflow-y-auto">
        {/* Generation — conditional, back to the original principle: only shown when
            something is happening or needs attention (running/failed). An idle/up-to-date
            lesson shows nothing here at all — "Up to date · Last attempt: 5 hours ago" was
            reviewed and judged unnecessary (it didn't tell the admin what to do), so this
            reverts to hidden-when-idle rather than a quieter idle line. Deliberately never
            implies the Draft card's content came FROM this run — a failed regenerate attempt
            and an existing draft from an earlier successful run are shown as independent
            facts (design point: generation attempt ≠ draft state). */}
        {(generating || failed) && (
          <div className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-3">
            <p className="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-2">
              Generation status
            </p>
            {generating ? (
              <>
                <div className="flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-sky-300 shrink-0" />
                  <span className="text-sm font-semibold text-on-surface">
                    {cancelRequested ? "Cancelling…" : "Generating…"}
                  </span>
                </div>
                <p className="mt-1 text-[12px] text-on-surface-variant">{generationPhase || "Preparing…"}</p>
                <button
                  onClick={() => lessonState.cancelGeneration()}
                  disabled={busy !== null || cancelRequested}
                  className="mt-2 w-full inline-flex items-center justify-center gap-1.5 h-8 rounded-lg border border-sky-500/30 text-sky-200 text-xs font-bold hover:bg-sky-500/20 transition-all disabled:opacity-60"
                >
                  {cancelRequested ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Square className="w-3.5 h-3.5" />}
                  {cancelRequested ? "Cancelling…" : "Cancel"}
                </button>
              </>
            ) : (
              <>
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-red-300 shrink-0" />
                  <span className="text-sm font-semibold text-on-surface">
                    {cancelled ? "Cancelled" : "Generation failed"}
                    {latestRun ? ` (attempt ${latestRun.attempt})` : ""}
                  </span>
                </div>
                <p className="mt-1 text-[12px] text-on-surface-variant">
                  {latestRun?.error || "The generation workflow did not complete."}
                </p>
                <button
                  onClick={() => lessonState.generate(false)}
                  disabled={busy !== null}
                  className="mt-2 w-full inline-flex items-center justify-center gap-1.5 h-8 rounded-lg bg-red-500/20 text-red-200 text-xs font-bold hover:bg-red-500/30 transition-all disabled:opacity-60"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> {cancelled ? "Try again" : "Retry"}
                </button>
              </>
            )}
          </div>
        )}

        {/* Health — one card, quiet when not reviewed, never a big empty box. */}
        {lesson.sections.length > 0 && (
          <div className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-3">
            <LessonHealth
              lesson={lesson}
              reviewRuns={reviewRuns}
              busyReview={busy === "review"}
              onRunReview={lessonState.runReview}
              onSetStatus={lessonState.setReviewRunStatus}
              onAcceptFix={lessonState.saveSection}
            />
          </div>
        )}

        {/* Research — a secondary action, never dominant on a Standard lesson. Kept
            functionally untouched (real e2e coverage asserts its exact copy/testids).
            Already renders its own bordered card (polish pass 3) — no extra wrapper here,
            or it would nest one card inside another. */}
        <ResearchAction
          research={research}
          researchError={researchError}
          alreadyGrounded={provenance?.mode === "research"}
          frameworkId={lesson.framework_id}
          busy={busy}
          onResearchGenerate={() => lessonState.generate(true)}
        />

        {/* ===== ADVANCED / DETAILS + SOURCE CITATIONS — research *evidence*, not lesson
             content. Moved out of the main column (2026-08-17) so the main flow reads as
             Sections → Exercises → Additional Learning only. Order under Research is
             deliberate: status → technical details → evidence. ===== */}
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
              <GroundingPanel prov={provenance} />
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

        <TranslationPanel contentId={lesson.id} />

        <CitationsPanel anchorId={CITATIONS_ANCHOR} citations={lesson.citations} compact />
      </div>
    </div>
    </div>
  )
}
