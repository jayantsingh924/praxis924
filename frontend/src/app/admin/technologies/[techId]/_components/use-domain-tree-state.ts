/*
 * Praxis924 — admin domain tree expansion state.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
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

  /**
   * True once this technology's state is real — either restored from storage or
   * seeded from the tree. Nothing is persisted before that.
   *
   * This guard is load-bearing. The hook mounts on the page *before* the domains
   * have loaded, so `tree` is briefly empty: the seeding effect finds nothing to
   * seed, and a persist that ran at that moment would write `[]`. On the next pass
   * the stored value is no longer `null`, so seeding is skipped forever and every
   * domain renders collapsed. An empty array is a legitimate stored state — the
   * admin collapsed everything — so it cannot be treated as "unset"; the fix is to
   * never write it speculatively in the first place.
   */
  const initialised = useRef(false)

  // Restore, if this technology has been visited before.
  useEffect(() => {
    initialised.current = false
    const stored = readStored(techId)
    if (stored) {
      setExpanded(new Set(stored))
      initialised.current = true
    } else {
      setExpanded(new Set())
    }
  }, [techId])

  // Otherwise open the top level once the tree arrives, so a fresh admin sees
  // structure rather than a wall of collapsed rows.
  useEffect(() => {
    if (initialised.current || tree.length === 0) return
    setExpanded(new Set(topLevelIds(tree)))
    initialised.current = true
  }, [techId, tree])

  // Persist only once the state means something.
  useEffect(() => {
    if (!initialised.current) return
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
