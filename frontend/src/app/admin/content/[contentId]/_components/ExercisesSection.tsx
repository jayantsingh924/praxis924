/*
 * Praxis924 — admin: editable exercises (add / edit / delete / reorder).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { Pencil, Trash2, Check, X, Plus, ChevronUp, ChevronDown, Loader2, Wand2 } from "lucide-react"
import { Exercise, ExerciseInput, ExerciseType } from "../../../../../services/admin-service"

const EX_LABELS: Record<string, string> = {
  mcq: "MCQ",
  fill_blank: "Fill in the blank",
  calculation: "Calculation",
}
const REVISE_SUGGESTIONS = [
  "Make it harder",
  "Simplify the wording",
  "Improve the distractors",
  "Add a clearer explanation",
]
const inputCls =
  "w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"

export function ExercisesSection({
  anchorId,
  exercises,
  onAdd,
  onSave,
  onRevise,
  onDelete,
  onReorder,
}: {
  anchorId: string
  exercises: Exercise[]
  onAdd: (input: ExerciseInput) => Promise<void>
  onSave: (id: string, input: ExerciseInput) => Promise<void>
  onRevise?: (id: string, instruction: string) => Promise<void>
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
            onRevise={onRevise ? (instruction) => onRevise(ex.id, instruction) : undefined}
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
  onRevise,
  onDelete,
  onMoveUp,
  onMoveDown,
}: {
  ex: Exercise
  index: number
  isFirst: boolean
  isLast: boolean
  onSave: (input: ExerciseInput) => Promise<void>
  onRevise?: (instruction: string) => Promise<void>
  onDelete: () => void
  onMoveUp: () => void
  onMoveDown: () => void
}) {
  const [editing, setEditing] = useState(false)
  // AI revise (prompt-driven rewrite of this exercise)
  const [revising, setRevising] = useState(false)
  const [reviseOpen, setReviseOpen] = useState(false)
  const [instruction, setInstruction] = useState("")

  const runRevise = async (text?: string) => {
    const instr = (text ?? instruction).trim()
    if (!instr || revising || !onRevise) return
    setRevising(true)
    try {
      await onRevise(instr)
      setInstruction("")
      setReviseOpen(false)
    } catch {
      /* error surfaced by hook */
    } finally {
      setRevising(false)
    }
  }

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
          {onRevise && (
            <button
              onClick={() => setReviseOpen((o) => !o)}
              className={`p-1.5 rounded-lg transition-colors ${reviseOpen ? "text-primary bg-primary/10" : "text-on-surface-variant hover:text-primary hover:bg-primary/10"}`}
              title="Revise with AI (give an instruction)"
            >
              <Wand2 className="w-4 h-4" />
            </button>
          )}
          <button onClick={() => setEditing(true)} className="p-1.5 rounded-lg text-on-surface-variant hover:text-primary hover:bg-primary/10 transition-colors" title="Edit">
            <Pencil className="w-4 h-4" />
          </button>
          <button onClick={onDelete} className="p-1.5 rounded-lg text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-colors" title="Delete">
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>

      {reviseOpen && onRevise && (
        <div className="mb-3 rounded-lg border border-primary/30 bg-[#141c17] p-3 space-y-2">
          <div className="flex items-start gap-2">
            <Wand2 className="w-4 h-4 text-primary shrink-0 mt-2.5" />
            <textarea
              value={instruction}
              onChange={(e) => setInstruction(e.target.value)}
              placeholder='Tell the AI what to change — e.g. "make it harder" or "the marked answer is wrong, fix it"'
              disabled={revising}
              rows={Math.min(10, Math.max(2, instruction.split("\n").length + 1))}
              className="flex-1 min-w-0 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary disabled:opacity-60 resize-y"
            />
            <div className="flex flex-col gap-2 shrink-0">
              <button
                onClick={() => runRevise()}
                disabled={revising || !instruction.trim()}
                className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
              >
                {revising ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
                <span className="hidden sm:inline">{revising ? "Revising…" : "Revise"}</span>
              </button>
              <button
                onClick={() => { setReviseOpen(false); setInstruction("") }}
                disabled={revising}
                className="h-9 w-9 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:bg-[#233029] transition-colors disabled:opacity-50 self-center"
                title="Close"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5 pl-6">
            {REVISE_SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => runRevise(s)}
                disabled={revising}
                className="text-[11px] px-2 py-0.5 rounded-full border border-[#3a4a40]/30 text-on-surface-variant hover:text-primary hover:border-primary/40 transition-colors disabled:opacity-50"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {revising ? (
        <div className="flex items-center gap-3 py-6 justify-center text-on-surface-variant text-sm">
          <Loader2 className="w-5 h-5 animate-spin text-primary" /> AI is revising this exercise…
        </div>
      ) : (
      <>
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
      </>
      )}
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
