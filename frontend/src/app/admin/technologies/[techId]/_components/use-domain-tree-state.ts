/*
 * Praxis924 — admin domain tree expansion state.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import type { DomainNode } from "../../../../../services/admin-service"

const STORAGE_PREFIX = "admin.domainTree.expanded"

const storageKey = (techId: string) => `${STORAGE_PREFIX}.${techId}`

/**
 * Ids of every domain at depth 0 — the default expansion when nothing is stored.
 *
 * All of them, not just those with sub-domains: a domain holding only learning paths
 * has no `children`, so filtering on that rendered a populated domain collapsed while
 * its emptier siblings sat open, which reads as broken.
 */
function topLevelIds(tree: DomainNode[]): string[] {
  return tree.map((n) => n.id)
}

function readStored(techId: string): string[] | null {
  try {
    const raw = window.localStorage.getItem(storageKey(techId))
    if (!raw) return null
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed.filter((v): v is string => typeof v === "string") : null
  } catch {
    return null   // quota/private-mode/corrupt JSON — fall back to defaults, never throw
  }
}

/**
 * Headless expansion state for the admin domain tree, persisted per technology.
 *
 * Deliberately holds no data and issues no requests — the tree renders whatever it
 * is given, and this hook only answers "is this node open?". Keeping the two apart
 * is what lets C4 add drag-and-drop without touching either.
 *
 * The stored value is read in an effect, never during render: `useAuthStore` already
 * taught us that reading browser storage synchronously in a component that the server
 * also renders produces a hydration mismatch (React #418). First paint uses the
 * defaults, then the stored set is applied.
 */
export function useDomainTreeState(techId: string, tree: DomainNode[]) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set())
  const hydrated = useRef(false)
  const seededFor = useRef<string | null>(null)

  // Load persisted state once per technology, before any write can clobber it.
  useEffect(() => {
    hydrated.current = false
    seededFor.current = null
    const stored = readStored(techId)
    if (stored) {
      setExpanded(new Set(stored))
      seededFor.current = techId
    } else {
      setExpanded(new Set())
    }
    hydrated.current = true
  }, [techId])

  // With nothing stored, open the top level once the tree arrives, so a fresh admin
  // sees structure rather than a wall of collapsed rows.
  useEffect(() => {
    if (!hydrated.current || seededFor.current === techId || tree.length === 0) return
    if (readStored(techId) === null) setExpanded(new Set(topLevelIds(tree)))
    seededFor.current = techId
  }, [techId, tree])

  // Persist. Guarded on `hydrated` so the initial empty set never overwrites a real
  // stored value during the first render pass.
  useEffect(() => {
    if (!hydrated.current) return
    try {
      window.localStorage.setItem(storageKey(techId), JSON.stringify(Array.from(expanded)))
    } catch {
      // Storage full or blocked — expansion state is a convenience, not data. Ignore.
    }
  }, [techId, expanded])

  const isExpanded = useCallback((id: string) => expanded.has(id), [expanded])

  const toggle = useCallback((id: string) => {
    setExpanded((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }, [])

  const expand = useCallback((id: string) => {
    setExpanded((prev) => (prev.has(id) ? prev : new Set(prev).add(id)))
  }, [])

  const expandAll = useCallback(() => {
    const all: string[] = []
    const walk = (nodes: DomainNode[]) => {
      for (const n of nodes) {
        all.push(n.id)
        walk(n.children)
      }
    }
    walk(tree)
    setExpanded(new Set(all))
  }, [tree])

  const collapseAll = useCallback(() => setExpanded(new Set()), [])

  return { isExpanded, toggle, expand, expandAll, collapseAll }
}
