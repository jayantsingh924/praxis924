/*
 * Praxis924 — admin Domain → Framework tree.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { ChevronsDownUp, ChevronsUpDown, FolderPlus, Library } from "lucide-react"
import type { Domain, DomainNode, Framework } from "../../../../../services/admin-service"
import { DomainRow, FrameworkRow, type DomainRowCallbacks, type FrameworkRowCallbacks } from "./DomainTreeRow"
import { useDomainTreeState } from "./use-domain-tree-state"

export interface DomainTreeProps {
  techId: string
  tree: DomainNode[]
  /** Learning paths grouped by `domain_id`, built once by the page. */
  frameworksByDomain: Record<string, Framework[]>
  callbacks: Omit<DomainRowCallbacks, "onToggle"> & FrameworkRowCallbacks & {
    onAddTopLevelDomain: () => void
  }
}

/**
 * Renders the Domain → Framework hierarchy for one technology.
 *
 * Holds no data of its own and issues no requests: the page owns loading and
 * mutations, this owns layout and expansion. C4 adds drag-and-drop by wrapping the
 * rows, not by rewriting them — which is why row rendering, tree recursion, and
 * expansion state are three separate modules.
 */
export function DomainTree({ techId, tree, frameworksByDomain, callbacks }: DomainTreeProps) {
  const { isExpanded, toggle, expandAll, collapseAll } = useDomainTreeState(techId, tree)

  const rowCallbacks: DomainRowCallbacks = {
    onToggle: toggle,
    onAddSubdomain: callbacks.onAddSubdomain,
    onAddFramework: callbacks.onAddFramework,
    onEditDomain: callbacks.onEditDomain,
    onDeleteDomain: callbacks.onDeleteDomain,
  }

  const renderNode = (node: DomainNode) => {
    const frameworks = frameworksByDomain[node.id] ?? []
    const expanded = isExpanded(node.id)

    return (
      <div key={node.id}>
        <DomainRow
          node={node}
          frameworkCount={frameworks.length}
          expanded={expanded}
          callbacks={rowCallbacks}
        />
        {expanded && (
          <div className="border-l border-[#3a4a40]/25 ml-3">
            {node.children.map(renderNode)}
            {frameworks.map((fw) => (
              <FrameworkRow
                key={fw.id}
                framework={fw}
                depth={node.depth + 1}
                callbacks={callbacks}
              />
            ))}
            {node.children.length === 0 && frameworks.length === 0 && (
              // Empty domains stay visible: they are valid drop targets in C4, and
              // hiding them would make an empty branch look like a missing one.
              <div
                style={{ paddingLeft: `${(node.depth + 1) * 0.85}rem` }}
                className="py-1.5 pl-6 text-xs text-on-surface-variant italic"
              >
                No learning paths yet
              </div>
            )}
          </div>
        )}
      </div>
    )
  }

  if (tree.length === 0) {
    return (
      <div className="text-center py-16 text-on-surface-variant">
        <Library className="w-10 h-10 mx-auto mb-3 opacity-50" />
        <p>No domains yet.</p>
        <p className="text-sm mt-1">
          Domains group this technology&apos;s learning paths — create one to start.
        </p>
        <button
          onClick={callbacks.onAddTopLevelDomain}
          className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary/10 text-primary hover:bg-primary/20 transition-colors text-sm font-semibold"
        >
          <FolderPlus className="w-4 h-4" /> New domain
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-2 flex-wrap border-b border-[#3a4a40]/30 pb-2">
        <h2 className="text-lg font-bold text-primary tracking-wide uppercase">Domains</h2>
        <div className="flex items-center gap-1 flex-wrap">
          {/* The labels collapse to icons under `sm`, so each button carries an
              aria-label too — otherwise these are unnamed icon buttons on a phone,
              which is exactly where an admin can least afford to guess. */}
          <button
            onClick={expandAll}
            aria-label="Expand all"
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-xs text-on-surface-variant hover:text-primary transition-colors"
          >
            <ChevronsUpDown className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Expand all</span>
          </button>
          <button
            onClick={collapseAll}
            aria-label="Collapse all"
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-xs text-on-surface-variant hover:text-primary transition-colors"
          >
            <ChevronsDownUp className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Collapse all</span>
          </button>
          <button
            onClick={callbacks.onAddTopLevelDomain}
            aria-label="New domain"
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-xs text-primary hover:bg-primary/10 transition-colors font-semibold"
          >
            <FolderPlus className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">New domain</span>
          </button>
        </div>
      </div>

      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-2 overflow-x-auto">
        {tree.map(renderNode)}
      </div>
    </div>
  )
}

/** Group a technology-wide framework list by `domain_id`, preserving order. */
export function groupFrameworksByDomain(frameworks: Framework[]): Record<string, Framework[]> {
  const grouped: Record<string, Framework[]> = {}
  for (const fw of frameworks) {
    if (!fw.domain_id) continue   // orphan guard: no domain means nowhere to render it
    ;(grouped[fw.domain_id] ??= []).push(fw)
  }
  return grouped
}

/** Frameworks whose `domain_id` matches no loaded domain — surfaced, never hidden. */
export function orphanFrameworks(frameworks: Framework[], domains: Domain[]): Framework[] {
  const ids = new Set(domains.map((d) => d.id))
  return frameworks.filter((fw) => !fw.domain_id || !ids.has(fw.domain_id))
}
