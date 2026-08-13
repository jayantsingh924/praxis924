/*
 * Praxis924 — admin: lesson detail state (load, poll, generate/publish/delete, inline edits).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import {
  adminService,
  extractError,
  ExerciseInput,
  LessonDetail,
  GenerationRun,
  LessonReviewRun,
  LessonProvenance,
  FrameworkResearch,
  ReviewRunStatus,
} from "../../../../../services/admin-service"

export type LessonBusy =
  | null | "generate" | "research" | "fill" | "publish" | "delete" | "revise" | "review"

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
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<LessonBusy>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const load = useCallback(async () => {
    try {
      const [data, runHistory, reviewHistory, prov] = await Promise.all([
        adminService.getContentFull(contentId),
        adminService.listRuns(contentId).catch(() => [] as GenerationRun[]),
        adminService.listReviewRuns(contentId).catch(() => [] as LessonReviewRun[]),
        // Non-fatal: provenance is observability. If it fails the panel and badge hide
        // themselves rather than taking the whole lesson page down with them.
        adminService.getLessonProvenance(contentId).catch(() => null),
      ])
      setLesson(data)
      setRuns(runHistory)
      setReviewRuns(reviewHistory)
      setProvenance(prov)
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
      await adminService.publishContent(contentId)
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
    research,
    researchError,
    loading,
    error,
    busy,
    setError,
    reload: load,
    generate,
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
