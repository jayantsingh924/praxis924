/*
 * Praxis924 — admin domain tree row rendering (presentational).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { ChevronDown, ChevronRight, CornerLeftUp, Edit, FolderPlus, Layers, Plus, Trash2 } from "lucide-react"
import type { Domain, DomainNode, Framework } from "../../../../../services/admin-service"

// Indentation per tree level. Tighter under `sm` so a deep tree still fits a 375px
// phone; the guide rail keeps the nesting legible at either size.
const INDENT_REM = { base: 0.85, sm: 1.35 }

export const rowIndentStyle = (depth: number) => ({
  paddingLeft: `${depth * INDENT_REM.base}rem`,
})

export interface DomainRowCallbacks {
  onToggle: (id: string) => void
  onAddSubdomain: (parent: DomainNode) => void
  onAddFramework: (domain: DomainNode) => void
  onEditDomain: (domain: Domain) => void
  onDeleteDomain: (domain: Domain) => void
  /** Promote a nested domain back to the top level — see the note on the button. */
  onPromoteDomain: (domain: Domain) => void
}

export interface FrameworkRowCallbacks {
  onOpenFramework: (fw: Framework) => void
  onEditFramework: (fw: Framework) => void
  onDeleteFramework: (fw: Framework) => void
}

/**
 * A domain row.
 *
 * The backend enforces **branch XOR leaf** (D9): a domain that already holds learning
 * paths cannot take sub-domains, and one with sub-domains cannot take learning paths.
 * Both add-buttons are disabled accordingly, with the reason in the tooltip — the UI
 * states the rule rather than letting the admin discover it through a 400 after the
 * click.
 */
export function DomainRow({
  node,
  frameworkCount,
  expanded,
  callbacks,
  dragHandle,
  isDropTarget = false,
  isCurrentParent = false,
  isInvalidDropTarget = false,
  invalidReason,
  dropZone,
}: {
  node: DomainNode
  frameworkCount: number
  expanded: boolean
  callbacks: DomainRowCallbacks
  /** C4 injects a drag handle here; without it the row is static. */
  dragHandle?: React.ReactNode
  isDropTarget?: boolean
  isCurrentParent?: boolean
  isInvalidDropTarget?: boolean
  invalidReason?: string
  /** Which band of the row the pointer is in, when this row is the target. */
  dropZone?: "before" | "inside" | "after" | null
}) {
  const isLeaf = frameworkCount > 0
  const isBranch = node.children.length > 0

  const canAddSubdomain = !isLeaf
  const canAddFramework = !isBranch

  // Distinct states while dragging, because "highlighted vs not" is not enough
  // signal to aim inside a nested tree: a legal destination, the parent it already
  // sits in (a no-op), and a destination D9 forbids.
  //
  // Nesting and repositioning also have to look different, or the two gestures are
  // indistinguishable mid-drag: nesting fills the row, positioning draws a line on
  // the edge the item will land against.
  const nesting = isDropTarget && dropZone === "inside"
  const positioning = isDropTarget && (dropZone === "before" || dropZone === "after")

  const dropClass = nesting
    ? "bg-primary/10 ring-1 ring-primary/50"
    : positioning
      ? dropZone === "before"
        ? "border-t-2 border-primary"
        : "border-b-2 border-primary"
      : isCurrentParent
        ? "ring-1 ring-on-surface-variant/30 bg-[#1d2a23]"
        : isInvalidDropTarget
          ? "opacity-40 ring-1 ring-red-500/40 cursor-not-allowed"
          : "hover:bg-[#1d2a23]"

  return (
    <div
      style={rowIndentStyle(node.depth)}
      title={isInvalidDropTarget ? invalidReason : undefined}
      data-drop-state={
        isDropTarget ? "valid" : isCurrentParent ? "current-parent" : isInvalidDropTarget ? "invalid" : undefined
      }
      data-drop-zone={isDropTarget ? dropZone : undefined}
      // Stable hook for browser tests: the drop bands are measured against this
      // element, so a spec must aim at the row, not at the text inside it.
      data-domain-row={node.id}
      className={["group flex items-center gap-1.5 rounded-lg pr-2 py-1.5 transition-colors", dropClass].join(" ")}
    >
      {dragHandle}

      {/* Always expandable, including empty domains: expanding one is how the admin
          sees it is genuinely empty, and it is a valid drop target in C4. Disabling
          the expander made the "No learning paths yet" state unreachable. */}
      <button
        onClick={() => callbacks.onToggle(node.id)}
        className="shrink-0 p-1 text-on-surface-variant hover:text-primary transition-colors"
        aria-expanded={expanded}
        aria-label={expanded ? `Collapse ${node.name}` : `Expand ${node.name}`}
      >
        {expanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
      </button>

      <span className="shrink-0 text-on-surface-variant">
        {node.icon ? <span className="text-sm">{node.icon}</span> : <Layers className="w-4 h-4" />}
      </span>

      <span className="min-w-0 flex-1 truncate font-semibold text-on-surface">{node.name}</span>

      <span className="shrink-0 hidden sm:inline text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
        {node.kind}
      </span>
      {frameworkCount > 0 && (
        <span className="shrink-0 text-[10px] font-mono text-primary bg-[#0f1714] px-2 py-0.5 rounded">
          {frameworkCount}
        </span>
      )}

      <div className="shrink-0 flex items-center gap-0.5 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity">
        <button
          onClick={() => callbacks.onAddSubdomain(node)}
          disabled={!canAddSubdomain}
          title={
            canAddSubdomain
              ? "Add sub-domain"
              : "This domain holds learning paths, so it cannot also hold sub-domains"
          }
          className="p-1 text-on-surface-variant hover:text-primary disabled:opacity-25 disabled:hover:text-on-surface-variant transition-colors"
        >
          <FolderPlus className="w-4 h-4" />
        </button>
        <button
          onClick={() => callbacks.onAddFramework(node)}
          disabled={!canAddFramework}
          title={
            canAddFramework
              ? "Add learning path"
              : "This domain holds sub-domains, so it cannot also hold learning paths"
          }
          className="p-1 text-on-surface-variant hover:text-primary disabled:opacity-25 disabled:hover:text-on-surface-variant transition-colors"
        >
          <Plus className="w-4 h-4" />
        </button>
        {/* Escape hatch. Dragging can nest a domain, but un-nesting by drag means
            hitting a ~10px edge band on a moving, auto-scrolling row — so it was
            possible to get a domain INTO a parent and then be unable to get it
            back out. A tree you can only nest in is a trap. This is deterministic:
            no aiming, one click, always available on a nested domain. */}
        {node.parent_domain_id && (
          <button
            onClick={() => callbacks.onPromoteDomain(node)}
            title="Move to top level"
            aria-label={`Move ${node.name} to top level`}
            className="p-1 text-on-surface-variant hover:text-primary transition-colors"
          >
            <CornerLeftUp className="w-4 h-4" />
          </button>
        )}
        <button
          onClick={() => callbacks.onEditDomain(node)}
          title="Edit domain"
          className="p-1 text-on-surface-variant hover:text-primary transition-colors"
        >
          <Edit className="w-4 h-4" />
        </button>
        <button
          onClick={() => callbacks.onDeleteDomain(node)}
          title="Delete domain"
          className="p-1 text-on-surface-variant hover:text-red-400 transition-colors"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}

/** A learning path leaf under a domain. */
export function FrameworkRow({
  framework,
  depth,
  callbacks,
  dragHandle,
  isDragging = false,
}: {
  framework: Framework
  depth: number
  callbacks: FrameworkRowCallbacks
  dragHandle?: React.ReactNode
  isDragging?: boolean
}) {
  return (
    <div
      style={rowIndentStyle(depth)}
      className={[
        "group flex items-center gap-1.5 rounded-lg pr-2 py-1.5 transition-colors hover:bg-[#1d2a23]",
        isDragging ? "opacity-50" : "",
      ].join(" ")}
    >
      {dragHandle}

      {/* Aligns the leaf with its siblings' expander column. */}
      <span className="shrink-0 w-6" aria-hidden />

      <button
        onClick={() => callbacks.onOpenFramework(framework)}
        className="min-w-0 flex-1 flex items-center gap-2 text-left"
      >
        {framework.icon && <span className="shrink-0 text-sm">{framework.icon}</span>}
        <span className="truncate text-on-surface group-hover:text-primary transition-colors">
          {framework.name}
        </span>
        <span className="shrink-0 hidden sm:inline text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
          {framework.learning_level}
        </span>
      </button>

      <div className="shrink-0 flex items-center gap-0.5 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity">
        <button
          onClick={() => callbacks.onEditFramework(framework)}
          title="Edit learning path"
          className="p-1 text-on-surface-variant hover:text-primary transition-colors"
        >
          <Edit className="w-4 h-4" />
        </button>
        <button
          onClick={() => callbacks.onDeleteFramework(framework)}
          title="Delete learning path"
          className="p-1 text-on-surface-variant hover:text-red-400 transition-colors"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}
