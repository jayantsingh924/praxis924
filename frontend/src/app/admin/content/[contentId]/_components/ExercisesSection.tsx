/*
 * Praxis924 — admin: editable exercises (add / edit / delete / reorder).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import { Pencil, Trash2, Check, X, Plus, ChevronUp, ChevronDown, Loader2 } from "lucide-react"
import { Exercise, ExerciseInput, ExerciseType } from "../../../../../services/admin-service"

const EX_LABELS: Record<string, string> = {
  mcq: "MCQ",
  fill_blank: "Fill in the blank",
  calculation: "Calculation",
}
const inputCls =
  "w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"

export function ExercisesSection({
  anchorId,
  exercises,
  onAdd,
  onSave,
  onDelete,
  onReorder,
}: {
  anchorId: string
  exercises: Exercise[]
  onAdd: (input: ExerciseInput) => Promise<void>
  onSave: (id: string, input: ExerciseInput) => Promise<void>
  onDelete: (id: string) => void
  onReorder: (orderedIds: string[]) => void
}) {
  const [adding, setAdding] = useState(false)

  const move = (index: number, dir: -1 | 1) => {
    const target = index + dir
    if (target < 0 || target >= exercises.length) return
    const ids = exercises.map((e) => e.id)
    ;[ids[index], ids[target]] = [ids[target], ids[index]]
    onReorder(ids)
  }

  return (
    <section id={anchorId} className="scroll-mt-32 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-on-surface">Exercises ({exercises.length})</h2>
        {!adding && (
          <button
            onClick={() => setAdding(true)}
            className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all"
          >
            <Plus className="w-4 h-4" /> Add exercise
          </button>
        )}
      </div>

      {adding && (
        <ExerciseForm
          onSubmit={async (input) => {
            await onAdd(input)
            setAdding(false)
          }}
          onCancel={() => setAdding(false)}
        />
      )}

      {exercises.length === 0 && !adding && (
        <p className="text-sm text-on-surface-variant">No exercises yet. Generate the lesson or add one manually.</p>
      )}

      <div className="space-y-3">
        {exercises.map((ex, i) => (
          <ExerciseRow
            key={ex.id}
            ex={ex}
            index={i + 1}
            isFirst={i === 0}
            isLast={i === exercises.length - 1}
            onSave={(input) => onSave(ex.id, input)}
            onDelete={() => onDelete(ex.id)}
            onMoveUp={() => move(i, -1)}
            onMoveDown={() => move(i, 1)}
          />
        ))}
      </div>
    </section>
  )
}

function ExerciseRow({
  ex,
  index,
  isFirst,
  isLast,
  onSave,
  onDelete,
  onMoveUp,
  onMoveDown,
}: {
  ex: Exercise
  index: number
  isFirst: boolean
  isLast: boolean
  onSave: (input: ExerciseInput) => Promise<void>
  onDelete: () => void
  onMoveUp: () => void
  onMoveDown: () => void
}) {
  const [editing, setEditing] = useState(false)

  if (editing) {
    return (
      <ExerciseForm
        initial={ex}
        onSubmit={async (input) => {
          await onSave(input)
          setEditing(false)
        }}
        onCancel={() => setEditing(false)}
      />
    )
  }

  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center justify-between mb-2 gap-2">
        <div className="flex items-center gap-2">
          <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/10 text-primary">
            {EX_LABELS[ex.exercise_type] || ex.exercise_type}
          </span>
          <span className="text-xs text-on-surface-variant">#{index}</span>
        </div>
        <div className="flex items-center gap-0.5">
          <button onClick={onMoveUp} disabled={isFirst} className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors disabled:opacity-30" title="Move up">
            <ChevronUp className="w-4 h-4" />
          </button>
          <button onClick={onMoveDown} disabled={isLast} className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors disabled:opacity-30" title="Move down">
            <ChevronDown className="w-4 h-4" />
          </button>
          <button onClick={() => setEditing(true)} className="p-1.5 rounded-lg text-on-surface-variant hover:text-primary hover:bg-primary/10 transition-colors" title="Edit">
            <Pencil className="w-4 h-4" />
          </button>
          <button onClick={onDelete} className="p-1.5 rounded-lg text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors" title="Delete">
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
      <p className="text-sm text-on-surface font-medium whitespace-pre-wrap">{ex.question}</p>
      {ex.options && ex.options.length > 0 && (
        <ul className="mt-2 space-y-1">
          {ex.options.map((o, idx) => (
            <li
              key={idx}
              className={`text-sm px-3 py-1.5 rounded-lg border ${
                o === ex.answer ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200" : "border-[#3a4a40]/20 text-on-surface-variant"
              }`}
            >
              {o}
            </li>
          ))}
        </ul>
      )}
      {ex.answer && (!ex.options || ex.options.length === 0) && <p className="mt-2 text-sm text-emerald-300">Answer: {ex.answer}</p>}
      {ex.solution && <p className="mt-2 text-xs text-on-surface-variant whitespace-pre-wrap">💡 {ex.solution}</p>}
    </div>
  )
}

function ExerciseForm({
  initial,
  onSubmit,
  onCancel,
}: {
  initial?: Exercise
  onSubmit: (input: ExerciseInput) => Promise<void>
  onCancel: () => void
}) {
  const [type, setType] = useState<ExerciseType>(initial?.exercise_type || "mcq")
  const [question, setQuestion] = useState(initial?.question || "")
  const [optionsText, setOptionsText] = useState((initial?.options || []).join("\n"))
  const [answer, setAnswer] = useState(initial?.answer || "")
  const [solution, setSolution] = useState(initial?.solution || "")
  const [saving, setSaving] = useState(false)

  const submit = async () => {
    if (!question.trim()) return
    const options = type === "mcq" ? optionsText.split("\n").map((s) => s.trim()).filter(Boolean) : null
    setSaving(true)
    try {
      await onSubmit({
        exercise_type: type,
        question: question.trim(),
        options,
        answer: answer.trim() || null,
        solution: solution.trim() || null,
      })
    } catch {
      /* error surfaced by hook */
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="bg-[#18221d] border border-primary/30 rounded-xl p-4 space-y-2.5">
      <select value={type} onChange={(e) => setType(e.target.value as ExerciseType)} className={inputCls}>
        <option value="mcq">MCQ</option>
        <option value="fill_blank">Fill in the blank</option>
        <option value="calculation">Calculation</option>
      </select>
      <textarea value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Question" rows={2} className={inputCls} />
      {type === "mcq" && (
        <textarea
          value={optionsText}
          onChange={(e) => setOptionsText(e.target.value)}
          placeholder="Options — one per line"
          rows={4}
          className={`${inputCls} font-mono`}
        />
      )}
      <input value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder={type === "mcq" ? "Correct answer (must match one option)" : "Answer"} className={inputCls} />
      <textarea value={solution} onChange={(e) => setSolution(e.target.value)} placeholder="Solution / explanation (optional)" rows={2} className={inputCls} />
      <div className="flex items-center gap-2">
        <button
          onClick={submit}
          disabled={saving || !question.trim()}
          className="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
        >
          {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
          {saving ? "Saving…" : "Save exercise"}
        </button>
        <button onClick={onCancel} className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg text-on-surface-variant hover:bg-[#233029] text-sm transition-colors">
          <X className="w-4 h-4" /> Cancel
        </button>
      </div>
    </div>
  )
}
