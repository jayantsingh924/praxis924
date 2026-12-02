/*
 * Praxis924 — admin Domain → Framework tree.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { DndContext, DragOverlay, pointerWithin, rectIntersection, type CollisionDetection } from "@dnd-kit/core"
import { ChevronsDownUp, ChevronsUpDown, FolderPlus, Library } from "lucide-react"
import type { Domain, DomainNode, Framework } from "../../../../../services/admin-service"
import { DomainRow, FrameworkRow, type DomainRowCallbacks, type FrameworkRowCallbacks } from "./DomainTreeRow"
import { DraggableRow } from "./DraggableRow"
import { useDomainTreeState } from "./use-domain-tree-state"
import { dragId, parseDragId, type DomainDnd } from "./use-domain-dnd"

export interface DomainTreeProps {
  tree: DomainNode[]
  /** Learning paths grouped by `domain_id`, built once by the page. */
  frameworksByDomain: Record<string, Framework[]>
  callbacks: Omit<DomainRowCallbacks, "onToggle"> & FrameworkRowCallbacks & {
    onAddTopLevelDomain: () => void
  }
  /** Supplied by the page; omit to render a static tree. */
  dnd?: DomainDnd
  /**
   * Expansion state is owned by the page and passed in — REQUIRED, not optional.
   *
   * It used to fall back to an instance created here, which meant two hooks wrote
   * to the same localStorage key. The unused one persisted its empty set over the
   * real one, and because a stored value then existed the default-expand seeding
   * never ran again: every domain rendered collapsed, permanently. One owner only.
   */
  treeState: ReturnType<typeof useDomainTreeState>
}

/**
 * Renders the Domain → Framework hierarchy for one technology.
 *
 * Holds no data of its own and issues no requests: the page owns loading and
 * mutations, this owns layout and expansion. C4 adds drag-and-drop by wrapping the
 * rows, not by rewriting them — which is why row rendering, tree recursion, and
 * expansion state are three separate modules.
 */
export function DomainTree({ tree, frameworksByDomain, callbacks, dnd, treeState }: DomainTreeProps) {
  const { isExpanded, toggle, expandAll, collapseAll } = treeState

  const rowCallbacks: DomainRowCallbacks = {
    onToggle: toggle,
    onAddSubdomain: callbacks.onAddSubdomain,
    onAddFramework: callbacks.onAddFramework,
    onEditDomain: callbacks.onEditDomain,
    onDeleteDomain: callbacks.onDeleteDomain,
    onPromoteDomain: callbacks.onPromoteDomain,
  }

  const renderNode = (node: DomainNode) => {
    const frameworks = frameworksByDomain[node.id] ?? []
    const expanded = isExpanded(node.id)

    // Three distinct drop states, not just "highlighted": a nested tree is very
    // hard to aim in when the only feedback is one colour.
    const verdict = dnd?.activeDragId && dnd.overDomainId === node.id
      ? dnd.verdictFor(node.id)
      : null

    const domainRow = (
      <DomainRow
        node={node}
        frameworkCount={frameworks.length}
        expanded={expanded}
        callbacks={rowCallbacks}
        isDropTarget={verdict?.state === "valid"}
        isCurrentParent={verdict?.state === "current-parent"}
        isInvalidDropTarget={verdict?.state === "invalid"}
        invalidReason={verdict?.state === "invalid" ? verdict.reason : undefined}
      />
    )

    return (
      <div key={node.id}>
        {dnd ? (
          <DraggableRow id={dragId("domain", node.id)} label={`Drag ${node.name}`} droppable>
            {(handle) => (
              <DomainRow
                node={node}
                frameworkCount={frameworks.length}
                expanded={expanded}
                callbacks={rowCallbacks}
                dragHandle={handle}
                isDropTarget={verdict?.state === "valid"}
                isCurrentParent={verdict?.state === "current-parent"}
                isInvalidDropTarget={verdict?.state === "invalid"}
                invalidReason={verdict?.state === "invalid" ? verdict.reason : undefined}
                dropZone={dnd?.dropZone}
              />
            )}
          </DraggableRow>
        ) : (
          domainRow
        )}
        {expanded && (
          <div className="border-l border-[#3a4a40]/25 ml-3">
            {node.children.map(renderNode)}
            {frameworks.map((fw) =>
              dnd ? (
                <DraggableRow key={fw.id} id={dragId("framework", fw.id)} label={`Drag ${fw.name}`} droppable={false}>
                  {(handle, isDragging) => (
                    <FrameworkRow
                      framework={fw}
                      depth={node.depth + 1}
                      callbacks={callbacks}
                      dragHandle={handle}
                      isDragging={isDragging}
                    />
                  )}
                </DraggableRow>
              ) : (
                <FrameworkRow
                  key={fw.id}
                  framework={fw}
                  depth={node.depth + 1}
                  callbacks={callbacks}
                />
              ),
            )}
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
        {dnd ? (
          <DndContext
            sensors={dnd.sensors}
            collisionDetection={pointerFirst}
            onDragStart={dnd.handlers.onDragStart}
            onDragOver={dnd.handlers.onDragOver}
            onDragEnd={dnd.handlers.onDragEnd}
            onDragCancel={dnd.handlers.onDragCancel}
          >
            {tree.map(renderNode)}
            <DragOverlay dropAnimation={null}>
              {dnd.activeDragId ? <DragPreview dnd={dnd} frameworksByDomain={frameworksByDomain} tree={tree} /> : null}
            </DragOverlay>
          </DndContext>
        ) : (
          tree.map(renderNode)
        )}
      </div>
    </div>
  )
}

/**
 * Resolve the drop target from the POINTER, not from the dragged element's box.
 *
 * `closestCenter` measures from the dragged item's rect, so in a dense tree it can
 * select a row the admin is not pointing at — observed dropping onto a neighbouring
 * domain while the cursor sat squarely on the intended one. Rows are full-width and
 * stacked, so the pointer is the only unambiguous signal. `rectIntersection` is the
 * fallback for the moment the pointer leaves every row (e.g. dragging over a gap).
 */
const pointerFirst: CollisionDetection = (args) => {
  const hits = pointerWithin(args)
  return hits.length > 0 ? hits : rectIntersection(args)
}

/** What follows the cursor mid-drag. Named, so the drop feedback reads clearly. */
function DragPreview({ dnd, frameworksByDomain, tree }: {
  dnd: DomainDnd
  frameworksByDomain: Record<string, Framework[]>
  tree: DomainNode[]
}) {
  const { kind, id } = parseDragId(dnd.activeDragId!)

  const findDomain = (nodes: DomainNode[]): DomainNode | undefined => {
    for (const n of nodes) {
      if (n.id === id) return n
      const hit = findDomain(n.children)
      if (hit) return hit
    }
    return undefined
  }

  const name =
    kind === "domain"
      ? findDomain(tree)?.name
      : Object.values(frameworksByDomain).flat().find((f) => f.id === id)?.name

  return (
    <div className="rounded-lg bg-[#1d2a23] border border-primary/50 px-3 py-1.5 text-sm text-on-surface shadow-lg">
      {name ?? "…"}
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
