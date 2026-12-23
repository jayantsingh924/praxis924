/*
 * Praxis924 — admin: lesson detail state (load, poll, generate/publish/delete, inline edits).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import {
  ExerciseInput,
  LessonDetail,
  GenerationRun,
  LessonReviewRun,
  LessonProvenance,
  LessonRevision,
  FrameworkResearch,
  ReviewRunStatus,
} from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

export type LessonBusy =
  | null | "generate" | "research" | "fill" | "publish" | "delete" | "revise" | "review" | "cancel"

/** D4: a one-time "generation just finished" notice. `kind: "draft"` = a published lesson
 * whose new content landed in an unpublished draft (G7) — counts describe the DRAFT, and
 * live content is untouched. `kind: "direct"` = an unpublished lesson whose content was
 * applied straight to the lesson — counts describe the lesson itself, no draft involved. */
export type CompletionNotice = {
  kind: "draft" | "direct"
  researchGrounded: boolean
  sections: number
  exercises: number
  citations: number
}

/** Cheap content signature for phase detection (D7) — changes on either a count change (a
 * section/exercise added or removed) or a content change (regenerated text), without needing
 * exact equality or expensive diffing. Good enough to tell "still the old batch" from "this
 * run's batch landed", never meant to be a real diff. `text` is pre-extracted by the caller
 * (sections use `.content`, exercises use `.question` — different field, same idea). */
function contentSignature(items: { id: string; text: string }[]): string {
  return items.map((i) => `${i.id}:${i.text.length}`).join("|")
}

export function useLesson(contentId: string) {
  const [lesson, setLesson] = useState<LessonDetail | null>(null)
  const [runs, setRuns] = useState<GenerationRun[]>([])
  const [reviewRuns, setReviewRuns] = useState<LessonReviewRun[]>([])
  // Grounding provenance. Loaded alongside the lesson and re-loaded by the generation poll,
  // so a regeneration that switches a lesson from seed- to research-grounded updates the
  // badge without a manual refresh.
  const [provenance, setProvenance] = useState<LessonProvenance | null>(null)
  // The FRAMEWORK's research state, so the lesson can offer (or explain the absence of) a
  // research-grounded action. Fetched here rather than derived from provenance: provenance
  // says how this lesson WAS made, which is a different question from what is available now.
  const [research, setResearch] = useState<FrameworkResearch | null>(null)
  // Distinguished from `research === null` deliberately. A swallowed failure here rendered
  // NOTHING — the research action silently disappeared, which is the same dead end this whole
  // surface exists to remove, and it hid a real 500 during verification. "Could not load" is
  // information; an absent panel is not.
  const [researchError, setResearchError] = useState(false)
  // The pending draft's own metadata (id, created_at) — fetched alongside provenance so the
  // "Research draft ready" banner can link straight to it ("View as learner") without
  // duplicating Workspace's own revision-fetching logic for every other row. Non-fatal: on
  // failure the banner just can't deep-link, same fallback pattern as provenance/research.
  const [draftRevision, setDraftRevision] = useState<LessonRevision | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  // Non-blocking notes from the server, e.g. "published, but no skill tag" (3.3).
  const [publishNotice, setPublishNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState<LessonBusy>(null)
  // D3: distinct from `busy === "cancel"` (which only covers the API call itself, a fast DB
  // write). Cancellation is COOPERATIVE — the workflow only notices between step boundaries —
  // so "Cancelling…" must keep showing across multiple polls until `generation_status` actually
  // stops being `generating`, not just until the cancel request was accepted.
  const [cancelRequested, setCancelRequested] = useState(false)
  // D7: captured the moment `generating` starts — the signature of whatever sections/exercises
  // existed BEFORE this run (0/0 for a fresh lesson, the OLD content for a regeneration). Phase
  // is read by comparing the CURRENT signature against this baseline, not the current lesson's
  // raw content — a regeneration already has non-empty sections the instant "generating" begins,
  // which a naive "sections.length === 0" check would misread as "still preparing" throughout.
  const generationBaselineRef = useRef<{ sections: string; exercises: string } | null>(null)
  const [generationPhase, setGenerationPhase] = useState<string | null>(null)
  // D4: the previous generation_status, so the completion notice fires exactly once on the
  // OBSERVED transition into "generated" — never merely because the lesson happens to be
  // `generated` on a later page load/reload.
  const prevGenerationStatusRef = useRef<string | null>(null)
  const [completionNotice, setCompletionNotice] = useState<CompletionNotice | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const load = useCallback(async () => {
    try {
      const [data, runHistory, reviewHistory, prov, revisions] = await Promise.all([
        adminService.getContentFull(contentId),
        adminService.listRuns(contentId).catch(() => [] as GenerationRun[]),
        adminService.listReviewRuns(contentId).catch(() => [] as LessonReviewRun[]),
        // Non-fatal: provenance is observability. If it fails the panel and badge hide
        // themselves rather than taking the whole lesson page down with them.
        adminService.getLessonProvenance(contentId).catch(() => null),
        // Non-fatal, same reasoning: only used to deep-link the draft-ready banner.
        adminService.listLessonRevisions(contentId).catch(() => [] as LessonRevision[]),
      ])
      setLesson(data)
      setRuns(runHistory)
      setReviewRuns(reviewHistory)
      setProvenance(prov)
      setDraftRevision(revisions.find((r) => r.is_draft) ?? null)
      // Chained, not parallel: the framework id comes from the lesson. Non-fatal — without it
      // the research action hides itself rather than taking the page down.
      if (data?.framework_id) {
        try {
          setResearch(await adminService.getFrameworkResearch(data.framework_id))
          setResearchError(false)
        } catch {
          setResearch(null)
          setResearchError(true)   // still non-fatal for the page, but no longer invisible
        }
      }
      setError(null)
      return data
    } catch (err) {
      setError(extractError(err, "Failed to load lesson"))
      return null
    } finally {
      setLoading(false)
    }
  }, [contentId])

  useEffect(() => {
    load()
    return () => {
      // Null the ref too: the poll effect only starts an interval when the ref
      // is empty, so a stale (cleared) id would block polling forever after a
      // contentId change.
      if (pollRef.current) {
        clearInterval(pollRef.current)
        pollRef.current = null
      }
    }
  }, [load])

  // Poll while generation is in progress.
  useEffect(() => {
    if (lesson?.generation_status === "generating") {
      if (!pollRef.current) pollRef.current = setInterval(load, 3000)
    } else if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [lesson?.generation_status, load])

  // D7 phase label + D4 completion notice. A SEPARATE effect from the polling one above,
  // deliberately: this one must re-run on every poll tick's fresh `lesson` (sections/exercises
  // actually changing) to advance the phase label, whereas the polling effect only needs to
  // react to `generation_status` itself changing — folding both into one effect would mean the
  // phase label gets computed once when "generating" starts and never again for the rest of
  // the run, since the string "generating" doesn't change between ticks.
  useEffect(() => {
    const status = lesson?.generation_status ?? null
    const prevStatus = prevGenerationStatusRef.current

    if (status === "generating" && lesson) {
      if (prevStatus !== "generating") {
        // Just started — baseline is whatever existed BEFORE this run (0/0 for a fresh
        // lesson, the OLD content for a regeneration).
        generationBaselineRef.current = {
          sections: contentSignature(lesson.sections.map((s) => ({ id: s.id, text: s.content || "" }))),
          exercises: contentSignature(lesson.exercises.map((e) => ({ id: e.id, text: e.question || "" }))),
        }
      }
      const baseline = generationBaselineRef.current
      const curSections = contentSignature(lesson.sections.map((s) => ({ id: s.id, text: s.content || "" })))
      const curExercises = contentSignature(lesson.exercises.map((e) => ({ id: e.id, text: e.question || "" })))
      setGenerationPhase(
        !baseline || curSections === baseline.sections
          ? "Preparing…"
          : curExercises === baseline.exercises
            ? "Writing exercises…"
            : "Finishing up…",
      )
    } else {
      setGenerationPhase(null)
      generationBaselineRef.current = null
      // Cancellation took effect (or the run finished on its own) — stop showing
      // "Cancelling…" once there is nothing left to cancel.
      setCancelRequested(false)

      // D4: fire exactly once, on the OBSERVED transition into "generated" — never merely
      // because the lesson happens to be `generated` on a later reload.
      if (prevStatus === "generating" && status === "generated" && lesson) {
        const isDraft = !!provenance?.draft_pending && !!draftRevision
        setCompletionNotice(
          isDraft
            ? {
                kind: "draft",
                researchGrounded: (provenance?.draft_research_citation_count ?? 0) > 0,
                sections: draftRevision?.section_count ?? 0,
                exercises: draftRevision?.exercise_count ?? 0,
                citations: provenance?.draft_citation_count ?? 0,
              }
            : {
                kind: "direct",
                researchGrounded: provenance?.mode === "research",
                sections: lesson.sections.length,
                exercises: lesson.exercises.length,
                citations: provenance?.citation_total ?? 0,
              },
        )
      }
    }

    prevGenerationStatusRef.current = status
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lesson, provenance, draftRevision])

  /**
   * `useResearch` is passed through as a TRI-STATE and must stay one: `undefined` keeps the
   * lesson's stored preference, `true` asks for research, `false` asks for standard. Collapsing
   * it to a boolean here would silently turn research off for every caller that never asked.
   *
   * A refused research request (no usable pack) surfaces its reason rather than falling back —
   * a standard draft that looks like a research draft is worse than an error, because only
   * provenance would reveal it and nobody would look.
   */
  const generate = useCallback(async (useResearch?: boolean) => {
    setBusy(useResearch ? "research" : "generate")
    setError(null)
    try {
      await adminService.generateContent(contentId, useResearch)
      await load()
    } catch (err) {
      setError(extractError(err, "Could not start generation"))
    } finally {
      setBusy(null)
    }
  }, [contentId, load])

  /**
   * D3: cooperative, not instant. This call only sets a flag the running workflow checks
   * between its own step boundaries — the in-flight step still finishes first, so the UI
   * must show "Cancelling…" rather than claiming the run has already stopped. The existing
   * 3s poll (already running while `generating`) picks up the eventual `failed` +
   * `was_cancelled` state; nothing here forces an immediate transition.
   */
  const cancelGeneration = useCallback(async () => {
    setBusy("cancel")
    setError(null)
    setCancelRequested(true)
    try {
      await adminService.cancelGeneration(contentId)
      await load()
    } catch (err) {
      setError(extractError(err, "Could not cancel — the run may already have finished"))
      setCancelRequested(false)
    } finally {
      setBusy(null)
    }
  }, [contentId, load])

  /** Token-frugal regenerate: fills only missing/empty parts. Runs as a durable DBOS
   * workflow — returns immediately; the existing "generating" poll picks up completion
   * and the outcome lands in `runs[0].result_summary`. */
  const fillGaps = useCallback(async (): Promise<string | null> => {
    setBusy("fill")
    setError(null)
    try {
      await adminService.fillGaps(contentId)
      await load()
      return "Fill-gaps started — this page updates automatically when it finishes."
    } catch (err) {
      setError(extractError(err, "Could not start fill-gaps"))
      return null
    } finally {
      setBusy(null)
    }
  }, [contentId, load])

  const publish = useCallback(async () => {
    setBusy("publish")
    setError(null)
    try {
      const res = await adminService.publishContent(contentId)
      setPublishNotice(res.warnings?.[0] ?? null)
      await load()
    } catch (err) {
      setError(extractError(err, "Publish failed"))
    } finally {
      setBusy(null)
    }
  }, [contentId, load])

  /** Deletes the lesson; returns its framework_id (for navigation) or null on failure. */
  const remove = useCallback(async (): Promise<string | null> => {
    setBusy("delete")
    setError(null)
    try {
      const fwId = lesson?.framework_id ?? null
      await adminService.deleteContent(contentId)
      return fwId
    } catch (err) {
      setError(extractError(err, "Delete failed"))
      setBusy(null)
      return null
    }
  }, [contentId, lesson?.framework_id])

  const updateMeta = useCallback(
    async (payload: { title?: string; topic?: string; level?: LessonDetail["level"]; summary?: string }) => {
      setError(null)
      try {
        const updated = await adminService.updateContent(contentId, payload)
        setLesson((prev) => (prev ? { ...prev, ...updated } : prev))
      } catch (err) {
        setError(extractError(err, "Could not save lesson details"))
        throw err
      }
    },
    [contentId],
  )

  const saveSection = useCallback(async (sectionId: string, content: string) => {
    setError(null)
    try {
      const updated = await adminService.updateSection(sectionId, { content })
      setLesson((prev) =>
        prev ? { ...prev, sections: prev.sections.map((s) => (s.id === sectionId ? { ...s, ...updated } : s)) } : prev,
      )
    } catch (err) {
      setError(extractError(err, "Could not save section"))
      throw err
    }
  }, [])

  /** AI-revise one section with a free-form instruction. */
  const reviseSection = useCallback(async (sectionId: string, instruction: string) => {
    setError(null)
    try {
      const updated = await adminService.reviseSection(sectionId, instruction)
      setLesson((prev) =>
        prev ? { ...prev, sections: prev.sections.map((s) => (s.id === sectionId ? { ...s, ...updated } : s)) } : prev,
      )
    } catch (err) {
      setError(extractError(err, "AI revision failed — the section was left unchanged"))
      throw err
    }
  }, [])

  /** AI-revise every generated section with one instruction. Runs as a durable DBOS
   * workflow — returns immediately; the existing "generating" poll picks up completion
   * and the outcome lands in `runs[0].result_summary`. */
  const reviseLesson = useCallback(async (instruction: string): Promise<string | null> => {
    setBusy("revise")
    setError(null)
    try {
      await adminService.reviseLesson(contentId, instruction)
      await load()
      return "Revision started — this page updates automatically when it finishes."
    } catch (err) {
      setError(extractError(err, "Could not start AI revision"))
      return null
    } finally {
      setBusy(null)
    }
  }, [contentId, load])

  const addExercise = useCallback(
    async (input: ExerciseInput) => {
      setError(null)
      try {
        const created = await adminService.createExercise(contentId, input)
        setLesson((prev) => (prev ? { ...prev, exercises: [...prev.exercises, created] } : prev))
      } catch (err) {
        setError(extractError(err, "Could not add exercise"))
        throw err
      }
    },
    [contentId],
  )

  const saveExercise = useCallback(async (exerciseId: string, input: ExerciseInput) => {
    setError(null)
    try {
      const updated = await adminService.updateExercise(exerciseId, input)
      setLesson((prev) =>
        prev ? { ...prev, exercises: prev.exercises.map((e) => (e.id === exerciseId ? updated : e)) } : prev,
      )
    } catch (err) {
      setError(extractError(err, "Could not save exercise"))
      throw err
    }
  }, [])

  /** AI-revise one exercise with a free-form instruction. */
  const reviseExercise = useCallback(async (exerciseId: string, instruction: string) => {
    setError(null)
    try {
      const updated = await adminService.reviseExercise(exerciseId, instruction)
      setLesson((prev) =>
        prev ? { ...prev, exercises: prev.exercises.map((e) => (e.id === exerciseId ? updated : e)) } : prev,
      )
    } catch (err) {
      setError(extractError(err, "AI revision failed — the exercise was left unchanged"))
      throw err
    }
  }, [])

  /** Manually run an independent quality review now (synchronous, ~seconds).
   * Prepends the new run to the review history on success. */
  const runReview = useCallback(async (): Promise<string | null> => {
    setBusy("review")
    setError(null)
    try {
      const run = await adminService.triggerReview(contentId)
      setReviewRuns((prev) => [run, ...prev])
      return "Quality review complete."
    } catch (err) {
      setError(extractError(err, "Could not run the quality review"))
      return null
    } finally {
      setBusy(null)
    }
  }, [contentId])

  /** Triage a review run (open → acknowledged/dismissed). */
  const setReviewRunStatus = useCallback(async (runId: string, status: ReviewRunStatus) => {
    setReviewRuns((prev) => prev.map((r) => (r.id === runId ? { ...r, status } : r)))
    try {
      await adminService.updateReviewRunStatus(contentId, runId, status)
    } catch (err) {
      setError(extractError(err, "Could not update review status"))
      await load()
    }
  }, [contentId, load])

  const removeExercise = useCallback(async (exerciseId: string) => {
    setError(null)
    try {
      await adminService.deleteExercise(exerciseId)
      setLesson((prev) => (prev ? { ...prev, exercises: prev.exercises.filter((e) => e.id !== exerciseId) } : prev))
    } catch (err) {
      setError(extractError(err, "Could not delete exercise"))
    }
  }, [])

  const reorderExercises = useCallback(
    async (orderedIds: string[]) => {
      setError(null)
      setLesson((prev) => {
        if (!prev) return prev
        const byId = new Map(prev.exercises.map((e) => [e.id, e]))
        const next = orderedIds.map((id) => byId.get(id)).filter((e): e is NonNullable<typeof e> => !!e)
        return { ...prev, exercises: next }
      })
      try {
        const fresh = await adminService.reorderExercises(contentId, orderedIds)
        setLesson((prev) => (prev ? { ...prev, exercises: fresh } : prev))
      } catch (err) {
        setError(extractError(err, "Could not reorder exercises"))
        await load()
      }
    },
    [contentId, load],
  )

  return {
    lesson,
    runs,
    reviewRuns,
    provenance,
    draftRevision,
    research,
    researchError,
    loading,
    error,
    publishNotice,
    busy,
    cancelRequested,
    generationPhase,
    completionNotice,
    dismissCompletionNotice: () => setCompletionNotice(null),
    setError,
    reload: load,
    generate,
    cancelGeneration,
    fillGaps,
    publish,
    remove,
    updateMeta,
    saveSection,
    reviseSection,
    reviseLesson,
    runReview,
    setReviewRunStatus,
    addExercise,
    saveExercise,
    reviseExercise,
    removeExercise,
    reorderExercises,
  }
}
