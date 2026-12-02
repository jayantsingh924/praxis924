/*
 * Praxis924 — drag wrapper for domain / learning-path rows.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Wraps a C3 row rather than replacing it: DomainRow / FrameworkRow stay purely
 * presentational and simply receive a `dragHandle` plus drop-state flags.
 */
"use client"

import { useDraggable, useDroppable, type DraggableAttributes } from "@dnd-kit/core"
import { GripVertical } from "lucide-react"
import type { ReactNode } from "react"

/** The handle is the only drag affordance — the row body stays clickable. */
function Handle({ listeners, attributes, label }: {
  listeners: Record<string, unknown> | undefined
  attributes: DraggableAttributes
  label: string
}) {
  return (
    <button
      {...attributes}
      {...listeners}
      aria-label={label}
      // touch-none: without it the browser claims the gesture for scrolling and
      // the touch sensor never fires on a tablet.
      className="shrink-0 p-1 text-on-surface-variant/50 hover:text-primary cursor-grab active:cursor-grabbing touch-none"
    >
      <GripVertical className="w-4 h-4" />
    </button>
  )
}

export function DraggableRow({
  id,
  label,
  droppable,
  children,
}: {
  id: string
  label: string
  /** Frameworks are draggable but never a drop target of their own. */
  droppable: boolean
  children: (handle: ReactNode, isDragging: boolean) => ReactNode
}) {
  const drag = useDraggable({ id })
  const drop = useDroppable({ id, disabled: !droppable })

  const handle = (
    <Handle listeners={drag.listeners} attributes={drag.attributes} label={label} />
  )

  return (
    <div
      ref={(node) => {
        drag.setNodeRef(node)
        if (droppable) drop.setNodeRef(node)
      }}
      style={
        drag.transform
          ? { transform: `translate3d(${drag.transform.x}px, ${drag.transform.y}px, 0)`, zIndex: 30, position: "relative" }
          : undefined
      }
    >
      {children(handle, drag.isDragging)}
    </div>
  )
}
