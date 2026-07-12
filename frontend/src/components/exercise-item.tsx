/*
 * Praxis924 — interactive exercise renderer (MCQ / fill-in-the-blank / calculation).
 * Shared by the lesson viewer and the full-screen practice workspace.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import { CheckCircle2, XCircle, Eye, Sparkles } from "lucide-react"
import { Exercise } from "../services/admin-service"
import { progressService } from "../services/progress-service"

const EX_LABELS: Record<string, string> = {
  mcq: "Multiple Choice",
  fill_blank: "Fill in the Blank",
  calculation: "Calculation",
}

export function ExerciseItem({
  ex,
  index,
  lessonId,
  onAnswered,
}: {
  ex: Exercise
  index: number
  lessonId: string
  /** Fired once, when the learner gives a definitive answer (MCQ pick / fill-blank check). */
  onAnswered?: (exerciseId: string) => void
}) {
  const [picked, setPicked] = useState<string | null>(null)
  const [revealed, setRevealed] = useState(false)
  const [typed, setTyped] = useState("")
  const [recorded, setRecorded] = useState(false)
  // Set once the attempt is recorded and wrong — powers the "Ask Lucy about
  // this" entry point (error-correction grounding is per-message, keyed off
  // this specific attempt id).
  const [wrongAttemptId, setWrongAttemptId] = useState<string | null>(null)

  const isCorrect = (val: string) =>
    !!ex.answer && val.trim().toLowerCase() === ex.answer.trim().toLowerCase()

  // Record the first definitive answer for this exercise (MCQ pick / fill-blank check).
  const recordOnce = (correct: boolean, answer: string) => {
    if (recorded) return
    setRecorded(true)
    onAnswered?.(ex.id)
    progressService.recordAttempt(ex.id, correct, lessonId, answer)
      .then(({ attemptId, isCorrect: recordedCorrect }) => {
        if (!recordedCorrect) setWrongAttemptId(attemptId)
      })
      .catch(() => {})
  }

  return (
    <div style={{ animationDelay: `${(index - 1) * 60}ms` }} className="animate-rise lift bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/25">
      <div className="flex items-center justify-between mb-2">
        <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/15 text-primary font-bold">
          {EX_LABELS[ex.exercise_type] || ex.exercise_type}
        </span>
        <span className="text-xs text-on-surface-variant">#{index}</span>
      </div>
      <p className="text-on-surface font-medium">{ex.question}</p>

      {/* MCQ */}
      {ex.exercise_type === "mcq" && ex.options && ex.options.length > 0 && (
        <ul className="mt-4 space-y-2">
          {ex.options.map((o, idx) => {
            const chosen = picked === o
            const correct = isCorrect(o)
            const letter = String.fromCharCode(65 + idx)
            let cls = "border-[#3a4a40]/30 hover:border-primary/40 hover:bg-[#1d2a23]"
            let badge = "bg-[#233029] text-on-surface-variant group-hover:bg-primary/20 group-hover:text-primary"
            if (picked) {
              if (correct) { cls = "border-emerald-500/50 bg-emerald-500/10"; badge = "bg-emerald-500/20 text-emerald-300" }
              else if (chosen) { cls = "border-red-500/50 bg-red-500/10"; badge = "bg-red-500/20 text-red-300" }
              else { cls = "border-[#3a4a40]/20 opacity-50" }
            }
            return (
              <li key={idx}>
                <button
                  onClick={() => { if (!picked) { setPicked(o); recordOnce(correct, o) } }}
                  disabled={!!picked}
                  className={`group w-full text-left text-sm px-3 py-2.5 rounded-xl border transition-all duration-150 flex items-center gap-3 ${picked ? "cursor-default" : "active:scale-[0.99]"} ${cls}`}
                >
                  <span className={`shrink-0 w-6 h-6 rounded-md grid place-items-center text-xs font-bold transition-colors ${badge}`}>{letter}</span>
                  <span className="flex-1 text-on-surface">{o}</span>
                  {picked && correct && <CheckCircle2 className="w-4 h-4 text-emerald-300 shrink-0" />}
                  {picked && chosen && !correct && <XCircle className="w-4 h-4 text-red-300 shrink-0" />}
                </button>
              </li>
            )
          })}
        </ul>
      )}

      {/* Fill in the blank */}
      {ex.exercise_type === "fill_blank" && (
        <div className="mt-3 flex gap-2">
          <input
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder="Your answer"
            className="flex-1 h-10 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
          />
          <button
            onClick={() => { setRevealed(true); if (typed.trim()) recordOnce(isCorrect(typed), typed) }}
            className="px-3 h-10 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all"
          >
            Check
          </button>
        </div>
      )}
      {ex.exercise_type === "fill_blank" && typed && revealed && (
        <p className={`mt-2 text-sm ${isCorrect(typed) ? "text-emerald-300" : "text-red-300"}`}>
          {isCorrect(typed) ? "Correct!" : `Answer: ${ex.answer}`}
        </p>
      )}

      {/* Calculation / reveal */}
      {(ex.exercise_type === "calculation" || (picked && ex.exercise_type === "mcq")) && (
        <div className="mt-3">
          {!revealed ? (
            <button
              onClick={() => setRevealed(true)}
              className="inline-flex items-center gap-1.5 text-xs text-primary hover:underline"
            >
              <Eye className="w-3.5 h-3.5" /> Show {ex.exercise_type === "calculation" ? "solution" : "explanation"}
            </button>
          ) : (
            <div className="text-sm text-on-surface-variant border-t border-[#3a4a40]/20 pt-2 mt-1">
              {ex.answer && <p className="text-emerald-300">Answer: {ex.answer}</p>}
              {ex.solution && <p className="mt-1">💡 {ex.solution}</p>}
            </div>
          )}
        </div>
      )}

      {wrongAttemptId && (
        <a
          href={`/chat?lesson_id=${lessonId}&exercise_attempt_id=${wrongAttemptId}`}
          className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-primary hover:underline"
        >
          <Sparkles className="w-3.5 h-3.5" /> Ask Lucy about this
        </a>
      )}
    </div>
  )
}
