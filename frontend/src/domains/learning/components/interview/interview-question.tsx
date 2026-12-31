/*
 * Praxis924 — one mock interview question, answered the way its kind asks for.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Mount with key={question.id}: the answer in progress belongs to one question.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { ArrowRight, Loader2, Play } from "lucide-react"
import { contentService, type RunResult } from "@/domains/curriculum/api/content-service"
import type { InterviewQuestion } from "@/domains/learning/api/interview-service"
import { CodeEditor } from "@/shared/ui/code-editor"
import { OptionText, QuestionText } from "@/shared/ui/markdown/question-text"

const FIELD =
  "w-full rounded-xl border border-outline-variant/30 bg-surface-container-high px-4 py-3 text-base text-on-surface placeholder:text-on-surface-variant/60 focus:outline-none focus:ring-2 focus:ring-primary/50"

export function InterviewQuestionCard({
  question, busy, onAnswer, onSkip,
}: {
  question: InterviewQuestion
  busy: boolean
  onAnswer: (response: string) => void
  onSkip: () => void
}) {
  const { kind, options } = question
  const [value, setValue] = useState(question.starter_code ?? "")
  const [run, setRun] = useState<RunResult | "running" | null>(null)
  const promptRef = useRef<HTMLDivElement>(null)
  const choosing = kind === "yes_no" || kind === "mcq"
  const ready = !busy && value.trim() !== "" && value !== question.starter_code

  // A new question replaces the old one, so keyboard and screen-reader users start at its top.
  useEffect(() => {
    promptRef.current?.focus({ preventScroll: true })
    promptRef.current?.closest("dialog")?.scrollTo(0, 0)
  }, [])

  // 1–4 pick an option, Enter sends it.
  useEffect(() => {
    if (!choosing) return
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || busy) return
      const picked = options[Number(e.key) - 1]
      if (picked) setValue(picked)
      else if (e.key === "Enter" && ready && !(e.target as HTMLElement).closest("button")) onAnswer(value)
    }
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [choosing, options, busy, ready, value, onAnswer])

  const runCode = async () => {
    setRun("running")
    try {
      setRun(await contentService.runCode(value))
    } catch {
      setRun({ ok: false, stdout: "", stderr: "", exit_code: -1, error: "Couldn't reach the code runner. You can still send your code." })
    }
  }

  return (
    <form
      className="space-y-5"
      onSubmit={(e) => { e.preventDefault(); if (ready) onAnswer(value) }}
    >
      <div ref={promptRef} tabIndex={-1} className="space-y-3 outline-none">
        <QuestionText className="text-lg font-medium leading-relaxed text-on-surface">
          {question.prompt}
        </QuestionText>
        {question.claim !== null && (
          <div className="rounded-xl border-l-4 border-primary/60 bg-surface-container-high px-4 py-3">
            <p className="mb-1 text-xs font-semibold text-on-surface-variant">Another candidate answered:</p>
            <OptionText>{question.claim}</OptionText>
            <p className="mt-3 font-semibold text-on-surface">Is that right?</p>
          </div>
        )}
      </div>

      {choosing && (
        <div role="radiogroup" aria-label="Your answer" className={kind === "yes_no" ? "grid grid-cols-2 gap-3" : "space-y-2.5"}>
          {options.map((option, n) => (
            <button
              key={option}
              type="button"
              role="radio"
              aria-checked={value === option}
              disabled={busy}
              onClick={() => setValue(option)}
              className={`flex w-full min-w-0 items-start gap-3 rounded-xl border px-4 text-left text-on-surface transition ${
                kind === "yes_no" ? "justify-center py-5 text-lg font-bold" : "py-3.5"
              } ${value === option ? "border-primary bg-primary/10" : "border-outline-variant/25 bg-surface-container-high hover:border-primary/50"}`}
            >
              {kind === "mcq" && <span aria-hidden className="mt-0.5 font-mono text-xs text-on-surface-variant">{n + 1}</span>}
              <span className="min-w-0"><OptionText>{option}</OptionText></span>
            </button>
          ))}
        </div>
      )}

      {kind === "fill_blank" && (
        <input
          aria-label="The missing word"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          maxLength={200}
          disabled={busy}
          autoComplete="off"
          autoCapitalize="off"
          spellCheck={false}
          placeholder="Type the missing word"
          className={`${FIELD} max-w-md`}
        />
      )}

      {kind === "explain" && (
        <div>
          <textarea
            aria-label="Your answer"
            value={value}
            onChange={(e) => setValue(e.target.value)}
            maxLength={8000}
            rows={5}
            disabled={busy}
            placeholder="Answer as you would say it out loud"
            className={`${FIELD} resize-y`}
          />
          <p className="mt-1.5 text-sm text-on-surface-variant">Two or three sentences are enough. English, Hindi or a mix is fine.</p>
        </div>
      )}

      {kind === "coding" && (
        <div className="space-y-3">
          <div className="h-80 overflow-hidden rounded-xl border border-outline-variant/30">
            <CodeEditor value={value} onChange={setValue} language={question.language ?? "plaintext"} />
          </div>
          {question.language === "python" ? (
            <button
              type="button"
              onClick={runCode}
              disabled={busy || run === "running" || !value.trim()}
              className="inline-flex h-10 items-center gap-2 rounded-lg border border-outline-variant/40 px-4 text-sm font-semibold text-on-surface hover:border-primary/50 disabled:opacity-50"
            >
              {run === "running" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />} Run code
            </button>
          ) : (
            <p className="text-sm text-on-surface-variant">Running code works for Python only. Your code is still read and marked.</p>
          )}
          {run && run !== "running" && (
            <pre role="status" className="max-h-48 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-surface-container-high p-4 font-mono text-xs text-on-surface">
              {run.error || [run.stdout, run.stderr].filter(Boolean).join("\n") || "It ran without errors and printed nothing. Add a print() to see a result."}
            </pre>
          )}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-outline-variant/15 pt-4">
        <button type="button" onClick={onSkip} disabled={busy} className="h-11 rounded-lg px-2 text-sm font-medium text-on-surface-variant hover:text-on-surface disabled:opacity-50">
          I don&apos;t know, skip
        </button>
        <button type="submit" disabled={!ready} className="inline-flex h-11 items-center gap-2 rounded-lg bg-primary px-5 text-sm font-bold text-on-primary transition hover:opacity-90 disabled:opacity-40">
          {busy ? <><Loader2 className="h-4 w-4 animate-spin" /> {choosing ? "Next" : "Reading your answer…"}</> : <>Next <ArrowRight className="h-4 w-4" /></>}
        </button>
      </div>
    </form>
  )
}
