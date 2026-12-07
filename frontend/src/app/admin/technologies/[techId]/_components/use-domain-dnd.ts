/*
 * Praxis924 — admin domain tree drag-and-drop behaviour (headless).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import {
  KeyboardSensor, PointerSensor, TouchSensor,
  useSensor, useSensors,
  type DragEndEvent, type DragOverEvent, type DragStartEvent,
} from "@dnd-kit/core"
import { sortableKeyboardCoordinates } from "@dnd-kit/sortable"
import { adminService } from "@/domains/curriculum/api/admin-service"
import {
  buildDomainTree,
  type Domain,
  type DomainNode,
  type Framework,
} from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

/** Drag ids are namespaced so a domain and a framework can never collide. */
export const dragId = (kind: "domain" | "framework", id: string) => `${kind}:${id}`
export const parseDragId = (raw: string) => {
  const [kind, ...rest] = raw.split(":")
  return { kind: kind as "domain" | "framework", id: rest.join(":") }
}

export type DropVerdict =
  | { state: "valid"; parentId: string | null }
  | { state: "current-parent" }
  | { state: "invalid"; reason: string }

/**
 * Where in a row the pointer is, which is what disambiguates the gesture.
 *
 * Dropping a domain onto a sibling could mean "reorder next to it" or "nest inside
 * it", and with only one drop zone per row the sibling case can never express
 * nesting at all — two top-level domains are always siblings. Splitting each row
 * into edge and centre bands is the standard tree-DnD answer (Notion, Workflowy,
 * VS Code's explorer) and makes both intents reachable without a modifier key.
 */
export type DropZone = "before" | "inside" | "after"

const EDGE_BAND = 0.36   // top/bottom 36% reorder; the middle 28% nests
// Widened from 0.28 after the bands proved unaimable in practice. On a ~36px row
// that was a 10px target while the tree auto-scrolls, so drops fell through to
// "nest" by default and a nested domain was very hard to pull back out. Nesting
// is now the deliberate act (aim at the middle) rather than the accidental one,
// and the row menu carries a deterministic "Move to top level" as the escape.

interface Args {
  techId: string
  domains: Domain[]
  frameworks: Framework[]
  setDomains: (next: Domain[]) => void
  setFrameworks: (next: Framework[]) => void
  onError: (message: string | null) => void
  /** Opens a collapsed domain — used by hover-to-expand while dragging. */
  expand: (domainId: string) => void
  isExpanded: (domainId: string) => boolean
}

const AUTO_EXPAND_MS = 500

export function useDomainDnd({
  techId, domains, frameworks, setDomains, setFrameworks, onError, expand, isExpanded,
}: Args) {
  const [activeDragId, setActiveDragId] = useState<string | null>(null)
  const [overDomainId, setOverDomainId] = useState<string | null>(null)
  const [dropZone, setDropZone] = useState<DropZone | null>(null)
  const autoExpandTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const autoExpandFor = useRef<string | null>(null)
  // The pointer is tracked directly: dnd-kit reports the dragged element's rect,
  // which is not where the admin is actually aiming inside a 24px row.
  const pointerY = useRef<number | null>(null)
  const dropZoneRef = useRef<DropZone | null>(null)
  // Mirrors activeDragId. onDragOver is a useCallback that must not be rebuilt on
  // every drag tick, so it cannot close over the state value — it read a stale
  // null and silently skipped the drop-zone maths entirely.
  const activeIdRef = useRef<string | null>(null)
  const overDomainIdRef = useRef<string | null>(null)

  const tree = useMemo(() => buildDomainTree(domains), [domains])
  const domainById = useMemo(() => new Map(domains.map((d) => [d.id, d])), [domains])

  const frameworkCounts = useMemo(() => {
    const counts = new Map<string, number>()
    for (const f of frameworks) {
      if (f.domain_id) counts.set(f.domain_id, (counts.get(f.domain_id) ?? 0) + 1)
    }
    return counts
  }, [frameworks])

  const childCounts = useMemo(() => {
    const counts = new Map<string, number>()
    for (const d of domains) {
      if (d.parent_domain_id) counts.set(d.parent_domain_id, (counts.get(d.parent_domain_id) ?? 0) + 1)
    }
    return counts
  }, [domains])

  /**
   * Sensors.
   *
   * Touch gets an activation *delay*: on a tablet a tap must still mean
   * expand/collapse, so a drag may only begin from a deliberate press-and-hold.
   * Pointer uses a small distance instead, so a desktop click is never eaten.
   */
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 220, tolerance: 8 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  )

  const isDescendant = useCallback(
    (ancestorId: string, candidateId: string): boolean => {
      let cur = domainById.get(candidateId)
      const seen = new Set<string>()
      while (cur?.parent_domain_id && !seen.has(cur.id)) {
        seen.add(cur.id)
        if (cur.parent_domain_id === ancestorId) return true
        cur = domainById.get(cur.parent_domain_id)
      }
      return false
    },
    [domainById],
  )

  /**
   * Can the dragged thing land on this domain? Mirrors the backend's D9
   * branch-XOR-leaf rule so an invalid drop is refused before a request is made,
   * never discovered through a 422 after the animation has finished.
   */
  const verdictFor = useCallback(
    (targetDomainId: string): DropVerdict => {
      if (!activeDragId) return { state: "invalid", reason: "" }
      const dragged = parseDragId(activeDragId)
      const target = domainById.get(targetDomainId)
      if (!target) return { state: "invalid", reason: "Unknown domain" }

      if (dragged.kind === "framework") {
        const current = frameworks.find((f) => f.id === dragged.id)
        if (current?.domain_id === targetDomainId) return { state: "current-parent" }
        if ((childCounts.get(targetDomainId) ?? 0) > 0) {
          return { state: "invalid", reason: "Holds sub-domains, so it cannot hold learning paths" }
        }
        return { state: "valid", parentId: targetDomainId }
      }

      if (dragged.id === targetDomainId) return { state: "invalid", reason: "Cannot drop onto itself" }
      if (isDescendant(dragged.id, targetDomainId)) {
        return { state: "invalid", reason: "Cannot move a domain into its own descendant" }
      }
      if (domainById.get(dragged.id)?.parent_domain_id === targetDomainId) {
        return { state: "current-parent" }
      }
      if ((frameworkCounts.get(targetDomainId) ?? 0) > 0) {
        return { state: "invalid", reason: "Holds learning paths, so it cannot hold sub-domains" }
      }
      return { state: "valid", parentId: targetDomainId }
    },
    [activeDragId, childCounts, domainById, frameworkCounts, frameworks, isDescendant],
  )

  const clearAutoExpand = useCallback(() => {
    if (autoExpandTimer.current) clearTimeout(autoExpandTimer.current)
    autoExpandTimer.current = null
    autoExpandFor.current = null
  }, [])

  useEffect(() => () => clearAutoExpand(), [clearAutoExpand])

  /**
   * Track the pointer while a drag is live, and recompute the drop band here.
   *
   * The band CANNOT be derived in `onDragOver`: dnd-kit fires that only when the
   * `over` target changes, not on every move. Computing it there froze the zone at
   * whatever edge the pointer happened to cross when it entered the row, so moving
   * within a row never changed the intent. Pointer movement is the actual signal.
   */
  useEffect(() => {
    if (!activeDragId) return
    const record = (e: PointerEvent | TouchEvent) => {
      const y = "touches" in e ? e.touches[0]?.clientY : e.clientY
      if (typeof y !== "number") return
      pointerY.current = y

      const domainId = overDomainIdRef.current
      const dragged = activeIdRef.current ? parseDragId(activeIdRef.current) : null
      if (!domainId || dragged?.kind !== "domain") return

      const rect = document.querySelector(`[data-domain-row="${domainId}"]`)?.getBoundingClientRect()
      if (!rect || rect.height <= 0) return
      const rel = (y - rect.top) / rect.height
      const zone: DropZone = rel < EDGE_BAND ? "before" : rel > 1 - EDGE_BAND ? "after" : "inside"
      if (zone !== dropZoneRef.current) {
        dropZoneRef.current = zone
        setDropZone(zone)
      }
    }
    // Capture phase on `document`, not bubble phase on `window`: dnd-kit's sensor
    // handles pointermove at the document level and stops it propagating, so a
    // window listener never fired and `pointerY` stayed frozen at the dragged
    // row's own centre — which made every drop resolve to the same band.
    const opts = { capture: true, passive: true } as const
    document.addEventListener("pointermove", record, opts)
    document.addEventListener("touchmove", record, opts)
    return () => {
      document.removeEventListener("pointermove", record, opts)
      document.removeEventListener("touchmove", record, opts)
    }
  }, [activeDragId])

  const onDragStart = useCallback((e: DragStartEvent) => {
    onError(null)
    setActiveDragId(String(e.active.id))
    activeIdRef.current = String(e.active.id)
    const rect = e.active.rect.current.initial
    if (rect) pointerY.current = rect.top + rect.height / 2
  }, [onError])

  const onDragOver = useCallback(
    (e: DragOverEvent) => {
      const rawOver = e.over ? String(e.over.id) : null
      if (!rawOver) {
        setOverDomainId(null)
        overDomainIdRef.current = null
        clearAutoExpand()
        return
      }
      const over = parseDragId(rawOver)
      // Hovering a learning path targets the domain that holds it.
      const domainId =
        over.kind === "domain"
          ? over.id
          : frameworks.find((f) => f.id === over.id)?.domain_id ?? null

      setOverDomainId(domainId)
      overDomainIdRef.current = domainId

      // Which band of the row is the pointer in? Learning paths are not
      // re-orderable, so a framework drag always means "put it in this domain".
      let zone: DropZone = "inside"
      const dragged = activeIdRef.current ? parseDragId(activeIdRef.current) : null
      if (domainId && pointerY.current !== null && dragged?.kind === "domain" && over.kind === "domain") {
        // Measure the row from the DOM, not from `e.over.rect`: dnd-kit caches
        // droppable rects, and auto-scrolling during a drag leaves that cache
        // stale — the band maths then reads the pointer against a row position
        // that has already moved, and every drop resolves to "inside".
        const el = document.querySelector(`[data-domain-row="${domainId}"]`)
        const rect = el?.getBoundingClientRect()
        if (rect && rect.height > 0) {
          const rel = (pointerY.current - rect.top) / rect.height
          zone = rel < EDGE_BAND ? "before" : rel > 1 - EDGE_BAND ? "after" : "inside"
        }
      }
      dropZoneRef.current = zone
      setDropZone(zone)

      // Hover-to-expand: holding over a collapsed domain opens it, so a nested
      // target is reachable without dropping and dragging a second time.
      if (domainId && !isExpanded(domainId)) {
        if (autoExpandFor.current !== domainId) {
          clearAutoExpand()
          autoExpandFor.current = domainId
          autoExpandTimer.current = setTimeout(() => {
            expand(domainId)
            clearAutoExpand()
          }, AUTO_EXPAND_MS)
        }
      } else {
        clearAutoExpand()
      }
    },
    [clearAutoExpand, expand, frameworks, isExpanded],
  )

  const onDragCancel = useCallback(() => {
    setActiveDragId(null)
    setOverDomainId(null)
    overDomainIdRef.current = null
    setDropZone(null)
    dropZoneRef.current = null
    activeIdRef.current = null
    clearAutoExpand()
  }, [clearAutoExpand])

  const onDragEnd = useCallback(
    async (e: DragEndEvent) => {
      const active = String(e.active.id)
      const rawOver = e.over ? String(e.over.id) : null
      setActiveDragId(null)
      setOverDomainId(null)
      overDomainIdRef.current = null
      setDropZone(null)
      activeIdRef.current = null
      clearAutoExpand()
      if (!rawOver || rawOver === active) return

      const dragged = parseDragId(active)
      const over = parseDragId(rawOver)
      const targetDomainId =
        over.kind === "domain"
          ? over.id
          : frameworks.find((f) => f.id === over.id)?.domain_id ?? null
      if (!targetDomainId) return

      // Snapshot for rollback: the optimistic update below is reverted wholesale
      // if any call fails, so a half-applied move never lingers on screen.
      const prevDomains = domains
      const prevFrameworks = frameworks

      // ---- framework moved between domains ----
      if (dragged.kind === "framework") {
        const verdict = verdictFor(targetDomainId)
        if (verdict.state !== "valid") return
        setFrameworks(
          frameworks.map((f) => (f.id === dragged.id ? { ...f, domain_id: targetDomainId } : f)),
        )
        try {
          await adminService.moveFramework(dragged.id, targetDomainId)
        } catch (err) {
          setFrameworks(prevFrameworks)
          onError(extractError(err, "Failed to move learning path"))
        }
        return
      }

      const draggedDomain = domainById.get(dragged.id)
      const targetDomain = domainById.get(targetDomainId)
      if (!draggedDomain || !targetDomain) return

      const zone = dropZoneRef.current ?? "inside"

      // ---- dropped on a row edge: position it beside the target ----
      // The target's parent becomes the new parent, so this covers reordering
      // among existing siblings AND moving into another branch at a chosen spot.
      if (zone !== "inside" && over.kind === "domain" && dragged.id !== targetDomainId) {
        const newParentId = targetDomain.parent_domain_id
        if (newParentId && isDescendant(dragged.id, newParentId)) return
        if (newParentId === dragged.id) return

        const siblings = domains
          .filter((d) => d.parent_domain_id === newParentId && d.id !== dragged.id)
          .sort((a, b) => a.order_index - b.order_index || a.name.localeCompare(b.name))
        const at = siblings.findIndex((d) => d.id === targetDomainId)
        if (at < 0) return

        const ordered = [...siblings]
        ordered.splice(zone === "before" ? at : at + 1, 0, draggedDomain)
        const orderIndex = new Map(ordered.map((d, i) => [d.id, i]))
        setDomains(
          domains.map((d) =>
            d.id === dragged.id
              ? { ...d, parent_domain_id: newParentId, order_index: orderIndex.get(d.id) ?? 0 }
              : orderIndex.has(d.id)
                ? { ...d, order_index: orderIndex.get(d.id)! }
                : d,
          ),
        )
        try {
          if (draggedDomain.parent_domain_id !== newParentId) {
            await adminService.moveDomain(dragged.id, newParentId)
          }
          await adminService.reorderDomains(techId, ordered.map((d) => d.id), newParentId)
        } catch (err) {
          setDomains(prevDomains)
          onError(extractError(err, "Failed to reorder domains"))
        }
        return
      }

      // ---- dropped on a row centre: nest inside the target ----
      const verdict = verdictFor(targetDomainId)
      if (verdict.state !== "valid") return

      setDomains(
        domains.map((d) => (d.id === dragged.id ? { ...d, parent_domain_id: targetDomainId } : d)),
      )
      expand(targetDomainId)   // reveal where it landed
      try {
        await adminService.moveDomain(dragged.id, targetDomainId)
        // A cross-parent drag implies both a move and a position: appending it to
        // its new siblings in one commit keeps this a single visual movement
        // rather than two jumps.
        const newSiblings = prevDomains
          .filter((d) => d.parent_domain_id === targetDomainId && d.id !== dragged.id)
          .sort((a, b) => a.order_index - b.order_index)
          .map((d) => d.id)
        await adminService.reorderDomains(techId, [...newSiblings, dragged.id], targetDomainId)
      } catch (err) {
        setDomains(prevDomains)
        onError(extractError(err, "Failed to move domain"))
      }
    },
    [clearAutoExpand, domainById, domains, expand, frameworks, onError, setDomains, setFrameworks, techId, verdictFor],
  )

  return {
    sensors,
    activeDragId,
    overDomainId,
    dropZone,
    tree,
    verdictFor,
    handlers: { onDragStart, onDragOver, onDragEnd, onDragCancel },
  }
}

export type DomainDnd = ReturnType<typeof useDomainDnd>
export type { DomainNode }
