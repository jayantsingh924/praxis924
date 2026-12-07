/*
 * Praxis924 — Lesson Planner: propose the lessons for one Learning Path, review, approve.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Deliberately the same shape as the Curriculum Planner one level up: propose, review,
 * approve, create. An author who has used one already knows this one, and neither can
 * write anything before a human has looked at it.
 */
"use client"

import { useState } from "react"
import { Loader2, Sparkles, Trash2, Undo2 } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { type ApplyLessonPlanResult, type PlannedLesson } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { Modal } from "@/shared/ui/modal"

type Step = "goal" | "review" | "done"

export function LessonPlannerModal({
  frameworkId,
  pathName,
  domainName,
  existingLessonCount,
  onClose,
  onApplied,
}: {
  frameworkId: string
  pathName: string
  domainName?: string | null
  existingLessonCount: number
  onClose: () => void
  onApplied: () => void
}) {
  const [step, setStep] = useState<Step>("goal")
  const [notes, setNotes] = useState("")
  const [planning, setPlanning] = useState(false)
  const [applying, setApplying] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [lessons, setLessons] = useState<PlannedLesson[]>([])
  const [countWarning, setCountWarning] = useState<string | null>(null)
  const [dropped, setDropped] = useState<Set<number>>(new Set())
  const [result, setResult] = useState<ApplyLessonPlanResult | null>(null)

  const toggle = (i: number) =>
    setDropped((prev) => {
      const next = new Set(prev)
      if (next.has(i)) next.delete(i)
      else next.add(i)
      return next
    })

  /** Exactly what will be sent — dropped lessons are absent, not marked. */
  const approved = () => lessons.filter((_, i) => !dropped.has(i))

  const handlePlan = async () => {
    setPlanning(true)
    setError(null)
    try {
      const plan = await adminService.planLessons(frameworkId, notes.trim() || undefined)
      setLessons(plan.lessons ?? [])
      setCountWarning(plan.count_warning ?? null)
      setDropped(new Set())
      setStep("review")
    } catch (err) {
      setError(extractError(err, "Could not plan lessons"))
    } finally {
      setPlanning(false)
    }
  }

  const handleApply = async () => {
    const payload = approved()
    if (payload.length === 0) return
    setApplying(true)
    setError(null)
    try {
      setResult(await adminService.applyLessonPlan(frameworkId, payload))
      setStep("done")
      onApplied()
    } catch (err) {
      setError(extractError(err, "Could not create the lessons"))
    } finally {
      setApplying(false)
    }
  }

  const keptCount = approved().length

  return (
    <Modal
      onClose={onClose}
      maxWidthClass="max-w-2xl"
      icon={<Sparkles className="w-5 h-5 text-primary" />}
      title={step === "done" ? "Lessons created" : `Plan lessons — ${pathName}`}
      footer={
        step === "review" ? (
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <p className="text-xs text-on-surface-variant">
              {keptCount} lesson{keptCount === 1 ? "" : "s"} will be created
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setStep("goal")}
                className="px-4 py-2 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
              >
                Back
              </button>
              <button
                onClick={handleApply}
                disabled={applying || keptCount === 0}
                className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary disabled:opacity-40 transition-colors"
              >
                {applying ? "Creating…" : `Approve & create ${keptCount}`}
              </button>
            </div>
          </div>
        ) : undefined
      }
    >
      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400 mb-4">
          {error}
        </div>
      )}

      {step === "goal" && planning && (
        <div className="py-10 text-center space-y-3" data-testid="lesson-planner-working">
          <Loader2 className="w-7 h-7 animate-spin text-primary mx-auto" />
          <p className="text-sm text-on-surface font-semibold">Planning lessons…</p>
          <p className="text-xs text-on-surface-variant">
            Working out what {pathName} needs to teach. This usually takes 10–30 seconds.
          </p>
          <p className="text-xs text-on-surface-variant opacity-70">
            Nothing is created — you will review the plan next.
          </p>
        </div>
      )}

      {step === "goal" && !planning && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[#3a4a40]/40 bg-[#18221d] p-3 text-sm">
            <p className="text-on-surface font-semibold mb-1.5">The planner will propose:</p>
            <ul className="space-y-0.5 text-on-surface-variant text-xs">
              <li>✓ An ordered list of lessons for <strong>{pathName}</strong></li>
              <li className="opacity-70">✗ Lesson content — generated separately, after approval</li>
            </ul>
            <p className="text-primary text-xs mt-2 font-semibold">
              Nothing is created until you review and approve it.
            </p>
          </div>

          {domainName && (
            <p className="text-xs text-on-surface-variant">
              Domain: <span className="font-mono">{domainName}</span>
            </p>
          )}

          {existingLessonCount > 0 && (
            <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-xs text-amber-300">
              This path already has {existingLessonCount} lesson
              {existingLessonCount === 1 ? "" : "s"}. Any proposal that repeats an existing
              title is skipped on approval, so nothing is duplicated.
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor="lesson-notes" className="text-xs uppercase tracking-wider text-on-surface-variant">
              Guidance (optional)
            </label>
            <textarea
              id="lesson-notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={2}
              placeholder="e.g. assume no prior programming experience; keep each lesson to one idea"
              className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 py-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={onClose}
              className="px-4 py-2 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handlePlan}
              disabled={planning}
              data-testid="lesson-planner-propose"
              className="px-4 py-2 rounded-lg bg-primary/15 text-primary text-sm font-semibold hover:bg-primary/25 disabled:opacity-40 transition-colors inline-flex items-center gap-2"
            >
              <Sparkles className="w-4 h-4" /> Generate Proposal
            </button>
          </div>
        </div>
      )}

      {step === "review" && (
        <div className="space-y-3" data-testid="lesson-planner-review">
          <p className="text-sm text-on-surface-variant">
            Review the lessons. Remove anything you do not want —{" "}
            <strong className="text-on-surface">only what remains is created.</strong>
          </p>

          {/* A count outlier is a prompt for judgement, not an error. The model was
              never given a target, so an unusual number may simply be true. */}
          {countWarning && (
            <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-xs text-amber-300">
              ⚠ {countWarning}
            </div>
          )}

          {lessons.length === 0 && (
            <p className="text-sm text-on-surface-variant italic py-6 text-center">
              The planner returned no lessons. Try again with some guidance.
            </p>
          )}

          <ol className="space-y-1">
            {lessons.map((l, i) => {
              const isDropped = dropped.has(i)
              return (
                <li
                  key={`${l.title}-${i}`}
                  data-planned-lesson={l.title}
                  className={[
                    "flex items-start gap-2 rounded-lg px-3 py-2 border",
                    isDropped
                      ? "border-[#3a4a40]/20 opacity-40"
                      : "border-[#3a4a40]/40 bg-[#18221d]",
                  ].join(" ")}
                >
                  <span className="text-xs font-mono text-on-surface-variant pt-0.5 w-5 shrink-0">
                    {i + 1}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm text-on-surface">{l.title}</span>
                      <span className="text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
                        {l.level}
                      </span>
                    </div>
                    {l.objective && (
                      <p className="text-xs text-on-surface-variant mt-0.5">{l.objective}</p>
                    )}
                    {l.review_flag && (
                      <p className="text-[11px] text-amber-300 mt-1">⚠ {l.review_flag}</p>
                    )}
                  </div>
                  <button
                    onClick={() => toggle(i)}
                    title={isDropped ? "Keep this lesson" : "Drop this lesson"}
                    aria-label={`${isDropped ? "Keep" : "Drop"} lesson ${l.title}`}
                    className="shrink-0 p-1 text-on-surface-variant hover:text-red-400 transition-colors"
                  >
                    {isDropped ? <Undo2 className="w-4 h-4" /> : <Trash2 className="w-4 h-4" />}
                  </button>
                </li>
              )
            })}
          </ol>
        </div>
      )}

      {step === "done" && result && (
        <div className="space-y-3" data-testid="lesson-planner-result">
          <p className="text-sm text-on-surface">
            Created <strong>{result.lessons_created}</strong> lesson
            {result.lessons_created === 1 ? "" : "s"} as drafts. Generate their content from
            the lesson list.
          </p>
          {result.skipped.length > 0 && (
            <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-sm text-amber-300">
              <p className="font-semibold">Skipped (already exist):</p>
              <ul className="list-disc list-inside text-xs mt-1 space-y-0.5">
                {result.skipped.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </div>
          )}
          <div className="flex justify-end pt-2">
            <button
              onClick={onClose}
              className="px-4 py-2 rounded-lg bg-primary/15 text-primary text-sm font-semibold hover:bg-primary/25 transition-colors"
            >
              Done
            </button>
          </div>
        </div>
      )}
    </Modal>
  )
}
