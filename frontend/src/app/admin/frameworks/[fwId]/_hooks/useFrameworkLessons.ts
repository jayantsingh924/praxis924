/*
 * Praxis924 — admin: framework lessons state (load, poll, per-row + bulk actions).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { ArrangeResult, ContentSummary, Framework } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

// Flat course outline: order is driven purely by order_index (created_at breaks ties).
const sortLessons = (arr: ContentSummary[]) =>
  [...arr].sort((a, b) => (a.order_index - b.order_index) || a.created_at.localeCompare(b.created_at))

export interface UseFrameworkLessons {
  framework: Framework | null
  items: ContentSummary[]
  loading: boolean
  error: string | null
  /** Non-blocking note from the last publish, e.g. "no skill tag" (fix-first-learner-onboarding 3.3). */
  publishNotice: string | null
  bulkActive: boolean
  busyIds: Set<string>
  setError: (e: string | null) => void
  reload: () => Promise<void>
  generateSyllabus: (payload: { subject?: string; notes?: string }) => Promise<void>
  generateAll: () => Promise<void>
  generateOne: (id: string) => Promise<void>
  publishOne: (id: string) => Promise<void>
  deleteOne: (id: string) => Promise<void>
  runBulk: (ids: string[], action: "generate" | "publish" | "delete") => Promise<void>
  /** Research-grounded generation for a selection, via the batch endpoint. Resolves to a
   *  human-readable summary, or null when it could not be started. */
  researchGenerateSelected: (ids: string[]) => Promise<string | null>
  reorder: (orderedIds: string[]) => Promise<void>
  arrange: () => Promise<ArrangeResult | null>
  insertAt: (
    index: number,
    data: {
      title: string
      topic?: string
      level: ContentSummary["level"]
      useResearch?: boolean
    },
  ) => Promise<void>
}

export function useFrameworkLessons(fwId: string): UseFrameworkLessons {
  const [framework, setFramework] = useState<Framework | null>(null)
  const [items, setItems] = useState<ContentSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [publishNotice, setPublishNotice] = useState<string | null>(null)   // 3.3
  const [bulkActive, setBulkActive] = useState(false)
  const [busyIds, setBusyIds] = useState<Set<string>>(new Set())
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const mutatingRef = useRef(false)

  const markBusy = (id: string, on: boolean) =>
    setBusyIds((prev) => {
      const next = new Set(prev)
      if (on) next.add(id)
      else next.delete(id)
      return next
    })

  const loadContent = useCallback(async () => {
    const fresh = await adminService.listContent(fwId)
    // A poll response that was in flight when a reorder/insert started would
    // snap the list back to the pre-mutation order — discard it.
    if (!mutatingRef.current) setItems(sortLessons(fresh))
    return fresh
  }, [fwId])

  const reload = useCallback(async () => {
    setLoading(true)
    try {
      const [fw, content] = await Promise.all([
        adminService.getFramework(fwId),
        adminService.listContent(fwId),
      ])
      setFramework(fw)
      setItems(sortLessons(content))
      setError(null)
    } catch (err) {
      setError(extractError(err, "Failed to load content"))
    } finally {
      setLoading(false)
    }
  }, [fwId])

  useEffect(() => {
    reload()
  }, [reload])

  // Poll while any lesson is generating, or while a bulk run is settling.
  const anyGenerating = items.some((i) => i.generation_status === "generating")
  const shouldPoll = anyGenerating || bulkActive
  useEffect(() => {
    if (!shouldPoll) {
      if (pollRef.current) {
        clearInterval(pollRef.current)
        pollRef.current = null
      }
      return
    }
    if (pollRef.current) return
    pollRef.current = setInterval(async () => {
      try {
        const fresh = await loadContent()
        if (bulkActive && !fresh.some((i) => i.generation_status === "generating" || i.generation_status === "pending")) {
          setBulkActive(false)
        }
      } catch {
        /* ignore transient errors */
      }
    }, 4000)
    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current)
        pollRef.current = null
      }
    }
  }, [shouldPoll, bulkActive, loadContent])

  const generateSyllabus = useCallback(
    async (payload: { subject?: string; notes?: string }) => {
      setError(null)
      try {
        await adminService.generateSyllabus(fwId, payload)
        await reload()
      } catch (err) {
        setError(extractError(err, "Syllabus generation failed"))
        throw err
      }
    },
    [fwId, reload],
  )

  const generateAll = useCallback(async () => {
    setError(null)
    try {
      await adminService.generateAll(fwId)
      setBulkActive(true)
      await loadContent()
    } catch (err) {
      setError(extractError(err, "Could not start bulk generation"))
    }
  }, [fwId, loadContent])

  const generateOne = useCallback(
    async (id: string) => {
      setError(null)
      markBusy(id, true)
      try {
        await adminService.generateContent(id)
        await loadContent() // becomes "generating"; polling takes over
      } catch (err) {
        setError(extractError(err, "Could not start generation"))
      } finally {
        markBusy(id, false)
      }
    },
    [loadContent],
  )

  const publishOne = useCallback(
    async (id: string) => {
      setError(null)
      markBusy(id, true)
      try {
        const res = await adminService.publishContent(id)
        setPublishNotice(res.warnings?.[0] ?? null)
        await loadContent()
      } catch (err) {
        setError(extractError(err, "Publish failed"))
      } finally {
        markBusy(id, false)
      }
    },
    [loadContent],
  )

  const deleteOne = useCallback(
    async (id: string) => {
      setError(null)
      markBusy(id, true)
      try {
        await adminService.deleteContent(id)
        setItems((prev) => prev.filter((i) => i.id !== id))
      } catch (err) {
        setError(extractError(err, "Delete failed"))
      } finally {
        markBusy(id, false)
      }
    },
    [],
  )

  /**
   * Research-grounded generation for a SELECTION, via the batch endpoint rather than N
   * single-lesson calls. The endpoint enqueues one durable run per lesson, so each lesson
   * still retrieves its own evidence and persists its own citations — a single run covering
   * many lessons would have to pick one evidence set for all of them.
   *
   * No external provider fetch happens: retrieval reads the pack's stored chunks, so a
   * 20-lesson batch costs the same Tavily/Jina quota as a 1-lesson batch, namely none.
   */
  const researchGenerateSelected = useCallback(
    async (ids: string[]): Promise<string | null> => {
      if (ids.length === 0) return null
      setError(null)
      setBusyIds((prev) => {
        const next = new Set(prev)
        ids.forEach((id) => next.add(id))
        return next
      })
      try {
        const result = await adminService.generateBatch(ids, true)
        await reload()
        // Report skips rather than swallowing them: an admin who selected twelve lessons and
        // silently got nine runs would wait for three that never started.
        if (result.skipped.length > 0) {
          const why = result.skipped.map((s) => `${s.lesson_id.slice(0, 8)} (${s.reason})`)
          setError(
            `Queued ${result.queued.length} with research. Skipped ${result.skipped.length}: ${why.join(", ")}`,
          )
        }
        return `Queued ${result.queued.length} lesson(s) for research-grounded generation.`
      } catch (err) {
        setError(extractError(err, "Research-grounded generation could not be started"))
        return null
      } finally {
        setBusyIds((prev) => {
          const next = new Set(prev)
          ids.forEach((id) => next.delete(id))
          return next
        })
      }
    },
    [reload],
  )

  const runBulk = useCallback(
    async (ids: string[], action: "generate" | "publish" | "delete") => {
      setError(null)
      const fns: Record<typeof action, (id: string) => Promise<unknown>> = {
        generate: (id) => adminService.generateContent(id, false),
        publish: (id) => adminService.publishContent(id),
        delete: (id) => adminService.deleteContent(id),
      }
      const fn = fns[action]
      setBusyIds((prev) => {
        const next = new Set(prev)
        ids.forEach((id) => next.add(id))
        return next
      })
      const results = await Promise.allSettled(ids.map(fn))
      setBusyIds((prev) => {
        const next = new Set(prev)
        ids.forEach((id) => next.delete(id))
        return next
      })
      const failures = results.filter((r) => r.status === "rejected").length
      if (failures > 0) {
        setError(`${failures} of ${ids.length} ${action} action(s) failed.`)
      }
      if (action === "generate") setBulkActive(true)
      await loadContent()
    },
    [loadContent],
  )

  const reorder = useCallback(
    async (orderedIds: string[]) => {
      setError(null)
      // Optimistic: reflect the new order immediately, then persist. The
      // mutatingRef tells the poll to discard in-flight stale responses.
      mutatingRef.current = true
      const byId = new Map(items.map((i) => [i.id, i]))
      const next = orderedIds.map((id) => byId.get(id)).filter((i): i is ContentSummary => !!i)
      const prev = items
      setItems(next.map((i, idx) => ({ ...i, order_index: idx })))
      try {
        const fresh = await adminService.reorderContent(fwId, orderedIds)
        setItems(sortLessons(fresh))
      } catch (err) {
        setItems(prev) // revert
        setError(extractError(err, "Could not save the new order"))
      } finally {
        mutatingRef.current = false
      }
    },
    [fwId, items],
  )

  const insertAt = useCallback(
    async (
      index: number,
      data: {
        title: string
        topic?: string
        level: ContentSummary["level"]
        useResearch?: boolean
      },
    ) => {
      setError(null)
      mutatingRef.current = true
      // Two round-trips (create, then reorder). If the reorder half fails the lesson
      // still exists — just appended rather than inserted — so the failure is reported
      // explicitly instead of leaving the outline showing an order the server rejected.
      let created: ContentSummary | { id: string } | null = null
      try {
        created = await adminService.createContent(fwId, {
          title: data.title,
          topic: data.topic,
          level: data.level,
          source: { topic: data.topic || data.title, points: [] }, // minimal draft; fill via Generate
          // Recorded at creation because Generate is a separate click — a choice held only
          // in component state would be gone by the time it mattered.
          use_research: data.useResearch,
        })
      } catch (err) {
        setError(extractError(err, "Could not insert lesson"))
        mutatingRef.current = false
        return
      }
      try {
        const ids = items.map((i) => i.id)
        const clamped = Math.max(0, Math.min(index, ids.length))
        ids.splice(clamped, 0, created.id)
        const fresh = await adminService.reorderContent(fwId, ids)
        setItems(sortLessons(fresh))
      } catch (err) {
        setError(
          extractError(
            err,
            "Lesson created, but it could not be moved into position — it is at the end of the list.",
          ),
        )
        // Re-read so the outline shows the server's real order rather than the intended one.
        mutatingRef.current = false
        await loadContent().catch(() => {})
      } finally {
        mutatingRef.current = false
      }
    },
    [fwId, items, loadContent],
  )

  const arrange = useCallback(async (): Promise<ArrangeResult | null> => {
    setError(null)
    try {
      return await adminService.arrangeContent(fwId)
    } catch (err) {
      setError(extractError(err, "AI arrange failed"))
      return null
    }
  }, [fwId])

  return {
    framework,
    items,
    loading,
    error,
    publishNotice,
    bulkActive,
    busyIds,
    setError,
    reload,
    generateSyllabus,
    generateAll,
    generateOne,
    publishOne,
    deleteOne,
    runBulk,
    researchGenerateSelected,
    reorder,
    arrange,
    insertAt,
  }
}
