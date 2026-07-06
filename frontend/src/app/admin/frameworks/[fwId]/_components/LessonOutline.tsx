/*
 * Praxis924 — admin: flat, drag-sortable lesson outline with inline insert points.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import { GripVertical, Plus, X, Check } from "lucide-react"
import { ContentSummary, LessonLevel } from "../../../../../services/admin-service"
import { LessonRow } from "./LessonRow"

export function LessonOutline({
  items,
  selected,
  busyIds,
  reorderable,
  onToggleSelect,
  onGenerate,
  onPublish,
  onDelete,
  onReorder,
  onInsert,
}: {
  items: ContentSummary[]
  selected: Set<string>
  busyIds: Set<string>
  reorderable: boolean
  onToggleSelect: (id: string) => void
  onGenerate: (id: string) => void
  onPublish: (id: string) => void
  onDelete: (id: string) => void
  onReorder: (orderedIds: string[]) => void
  onInsert: (index: number, data: { title: string; topic?: string; level: LessonLevel }) => void
}) {
  const [dragIndex, setDragIndex] = useState<number | null>(null)
  const [overIndex, setOverIndex] = useState<number | null>(null)
  const [dragAllowed, setDragAllowed] = useState(false)
  const [insertIndex, setInsertIndex] = useState<number | null>(null)

  const handleDrop = (target: number) => {
    if (dragIndex === null || dragIndex === target) return
    const ids = items.map((i) => i.id)
    const [moved] = ids.splice(dragIndex, 1)
    // After removal, index `target` is already "after the hovered row" for
    // downward drags — the old `target - 1` made dropping one row down a no-op
    // and made the last position unreachable.
    ids.splice(target, 0, moved)
    onReorder(ids)
  }

  const reset = () => {
    setDragIndex(null)
    setOverIndex(null)
    setDragAllowed(false)
  }

  return (
    <div>
      {reorderable && <InsertSlot index={0} active={insertIndex === 0} onOpen={setInsertIndex} onClose={() => setInsertIndex(null)} onInsert={onInsert} />}

      {items.map((item, idx) => (
        <div key={item.id}>
          <div
            draggable={dragAllowed}
            onDragStart={(e) => {
              setDragIndex(idx)
              e.dataTransfer.effectAllowed = "move"
            }}
            onDragEnd={reset}
            onDragOver={(e) => {
              if (dragIndex === null) return
              e.preventDefault()
              if (overIndex !== idx) setOverIndex(idx)
            }}
            onDrop={(e) => {
              e.preventDefault()
              handleDrop(idx)
              reset()
            }}
            className={overIndex === idx && dragIndex !== null && dragIndex !== idx ? "rounded-xl ring-2 ring-primary/60" : ""}
          >
            <LessonRow
              item={item}
              position={idx + 1}
              selected={selected.has(item.id)}
              busy={busyIds.has(item.id)}
              dragging={dragIndex === idx}
              dragHandle={
                reorderable ? (
                  <button
                    onMouseDown={() => setDragAllowed(true)}
                    onMouseUp={() => setDragAllowed(false)}
                    className="shrink-0 cursor-grab active:cursor-grabbing text-on-surface-variant hover:text-primary transition-colors touch-none"
                    title="Drag to reorder"
                    aria-label="Drag to reorder"
                  >
                    <GripVertical className="w-4 h-4" />
                  </button>
                ) : undefined
              }
              onToggleSelect={() => onToggleSelect(item.id)}
              onGenerate={() => onGenerate(item.id)}
              onPublish={() => onPublish(item.id)}
              onDelete={() => onDelete(item.id)}
            />
          </div>

          {reorderable && (
            <InsertSlot
              index={idx + 1}
              active={insertIndex === idx + 1}
              onOpen={setInsertIndex}
              onClose={() => setInsertIndex(null)}
              onInsert={onInsert}
            />
          )}
        </div>
      ))}
    </div>
  )
}

function InsertSlot({
  index,
  active,
  onOpen,
  onClose,
  onInsert,
}: {
  index: number
  active: boolean
  onOpen: (i: number) => void
  onClose: () => void
  onInsert: (index: number, data: { title: string; topic?: string; level: LessonLevel }) => void
}) {
  const [title, setTitle] = useState("")
  const [topic, setTopic] = useState("")
  const [level, setLevel] = useState<LessonLevel>("basic")

  if (active) {
    const submit = () => {
      if (!title.trim()) return
      onInsert(index, { title: title.trim(), topic: topic.trim() || undefined, level })
      setTitle("")
      setTopic("")
      setLevel("basic")
      onClose()
    }
    return (
      <div className="my-2 flex items-center gap-2 flex-wrap bg-[#0f1714] border border-primary/40 rounded-lg p-2">
        <input
          autoFocus
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") submit()
            if (e.key === "Escape") onClose()
          }}
          placeholder="New chapter title…"
          className="h-9 flex-1 min-w-[160px] bg-[#18221d] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
        />
        <input
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="Topic (optional)"
          className="h-9 w-40 bg-[#18221d] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
        />
        <select
          value={level}
          onChange={(e) => setLevel(e.target.value as LessonLevel)}
          className="h-9 bg-[#18221d] border border-[#3a4a40]/30 rounded-lg px-2 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
        >
          <option value="basic">Basic</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <button
          onClick={submit}
          disabled={!title.trim()}
          className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
        >
          <Check className="w-4 h-4" /> Add
        </button>
        <button
          onClick={onClose}
          className="h-9 w-9 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    )
  }

  return (
    <div className="group h-3 flex items-center justify-center relative">
      <button
        onClick={() => onOpen(index)}
        className="opacity-0 group-hover:opacity-100 transition-opacity inline-flex items-center gap-1 text-[11px] text-primary hover:text-primary/80 bg-[#0f1714] px-2 py-0.5 rounded-full border border-primary/30"
      >
        <Plus className="w-3 h-3" /> Insert chapter
      </button>
    </div>
  )
}
