/*
 * Praxis924 — the diagnostic panel: find out what the learner already knows (ADR 0032).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Shown on /goal when the path contains skills Praxis has no evidence for. The framing matters
 * as much as the mechanism: this is Praxis admitting what it does not know, not a test the
 * learner can fail. Getting an item wrong simply establishes that the skill is a gap — which is
 * the honest outcome, and exactly what the journey is then built from.
 *
 * There is no stored session: the plan is recomputed server-side on every call, so closing the
 * panel mid-way costs nothing and reopening resumes by itself.
 */
"use client"

import Link from "next/link"
import { OptionText, QuestionText } from "@/shared/ui/markdown/question-text"
import { useCallback, useEffect, useState } from "react"
import { ArrowRight, CheckCircle2, Loader2, Sparkles, X, XCircle } from "lucide-react"
import { diagnosticService, DiagnosticAnswer, DiagnosticItem, DiagnosticPlan } from "../api/goal-path-service"
import { extractError } from "@/shared/api/errors"
import { mark } from "../api/journey-service"
import { planEffect, SkillVerdict } from "./skill-check-results"

export function DiagnosticPanel({ onAssessed, onPending, showIdleStatus = false }: {
  onAssessed: () => void
  /** When there is nothing to ask, say why (the /goal page) instead of rendering nothing
   *  (the dashboard, which has its own next step and no room for a status note). */
  showIdleStatus?: boolean
  /** Reports whether anything is still waiting to be assessed, so a host surface can decide
   *  what to show INSTEAD (the dashboard hides Today's Mission while this is true). The panel
   *  stays the single owner of that question — no caller re-derives it. */
  onPending?: (pending: boolean) => void
}) {
  const [plan, setPlan] = useState<DiagnosticPlan | null>(null)
  // Report "pending" only once the plan has actually loaded. Reporting `false` on the first
  // render (plan still null) made /goal flash its fallback next-step card before this panel
  // replaced it.
  const [loaded, setLoaded] = useState(false)
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  // The question just answered, kept on screen with its result until the learner moves on.
  // Swapping straight to the next question hid whether the answer was right.
  const [answered, setAnswered] = useState<{
    item: DiagnosticItem
    current: DiagnosticPlan["current"]
    choice: string | null
    result: DiagnosticAnswer
  } | null>(null)
  // The check was finished HERE, so its summary is news; a returning learner needs no card.
  const [finishedNow, setFinishedNow] = useState(false)

  const load = useCallback(async () => {
    try {
      setPlan(await diagnosticService.plan())
    } catch {
      setPlan(null)      // silent: this is an offer, never an error the learner must handle
    } finally {
      setLoaded(true)
    }
  }, [])

  useEffect(() => { load() }, [load])
  useEffect(() => {
    // The last answer's result still belongs to the check: the host's own next step waits for it.
    if (loaded) onPending?.(plan?.status === "in_progress" || answered !== null)
  }, [loaded, plan, answered, onPending])

  const answer = async (choice: string | null) => {
    if (!plan?.next_item || busy) return
    setBusy(true)
    setError(null)
    try {
      const item = plan.next_item
      const result = await diagnosticService.answer(item.exercise_id, choice)
      setAnswered({ item, current: plan.current, choice, result })
      setPlan(result.plan)
      // The path changes as evidence arrives — the caller owns re-reading it.
      onAssessed()
    } catch (err) {
      setError(extractError(err, "Could not record that answer"))
    } finally {
      setBusy(false)
    }
  }

  const next = () => {
    setAnswered(null)
    if (plan?.status !== "in_progress") setFinishedNow(true)
  }

  if (!plan?.has_goal) return null
  const unassessable = plan.unassessable ?? []
  const uncheckedNote = unassessable.length > 0 && (
    <p className="text-[12px] text-on-surface-variant" data-testid="diagnostic-unassessable">
      Praxis can&apos;t check {nameList(unassessable)} yet, so {unassessable.length === 1 ? "it stays" : "they stay"} on
      your plan. Practice will show what you already know.
    </p>
  )

  // D11: switch on the server's status. "All set" is said ONLY for a real finish; an empty
  // check (nothing Praxis could ask) used to read as done too (audit F4).
  if (plan.status === "complete" && !answered) {
    // Celebrate only the finish the learner just made here; a returning learner needs no card.
    if (!finishedNow) return null
    const p = plan.progress
    return (
      <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/[0.06] p-4 space-y-1.5 animate-rise" data-testid="diagnostic-complete">
        <p className="text-sm font-bold text-on-surface inline-flex items-center gap-1.5">
          <CheckCircle2 className="w-4 h-4 text-emerald-300" /> Skill check done
        </p>
        <p className="text-[12px] text-on-surface-variant">
          {p && `You got ${p.correct} of ${p.answered} right across ${p.skills_done === 1 ? "1 skill" : `${p.skills_done} skills`}. `}
          Your plan is updated.
        </p>
        {uncheckedNote}
        <Link href="/goal#skill-check" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
          See your answers and what changed <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    )
  }
  if (!answered && (plan.status === "nothing_to_assess" || !plan.next_item)) {
    if (!showIdleStatus || unassessable.length === 0) return null
    return (
      <div className="rounded-xl border border-[#3a4a40]/30 bg-[#18221d] p-4 space-y-1" data-testid="diagnostic-nothing-to-assess">
        <p className="text-sm font-bold text-on-surface">No skill check yet</p>
        {uncheckedNote}
      </div>
    )
  }

  const progress = plan.progress
  const remaining = plan.remaining_count ?? 0
  // Name them where practical: "2 skills" tells a learner nothing about what is coming.
  const pendingNames = plan.skills
    .filter((sk) => !sk.assessed && sk.items_available > 0)
    .map((sk) => sk.skill_name)
    .slice(0, 3)

  if (!open) {
    return (
      <div className="rounded-2xl border border-sky-500/30 bg-gradient-to-br from-sky-500/[0.09] to-transparent p-5 flex flex-wrap items-center gap-4">
        <div className="hidden sm:flex w-11 h-11 rounded-xl bg-sky-500/15 text-sky-300 items-center justify-center shrink-0">
          <Sparkles className="w-5 h-5" />
        </div>
        <div className="flex-1 min-w-[14rem]">
          <p className="text-base text-on-surface font-bold">Take a quick skill check</p>
          {/* The sentence this whole feature exists for: not knowing yet is a fact about
              PRAXIS, not about the learner. Said in plain words — "evidence" was engine jargon. */}
          <p className="text-sm text-on-surface-variant mt-0.5">
            {pendingNames.length
              ? `A few questions on ${pendingNames.join(", ")}${remaining > pendingNames.length ? " and more" : ""}.`
              : `A few questions on ${remaining === 1 ? "1 skill" : `${remaining} skills`} in your goal.`}{" "}
            Lessons for anything you already know come off your plan.
            {progress && ` ${questionRange(progress.left_min, progress.left_max)}${progress.answered ? " left" : ""}.`}
          </p>
        </div>
        {/* D4 (dashboard-ia-runtime.spec.ts): "exactly one primary CTA" is measured by
            `[data-journey-primary]`, and `MissionLine` is gated OFF while assessment is
            pending (dashboard/page.tsx) — so THIS is the only actionable control on the page
            for a brand-new goal, and it must carry the same marker or the count reads zero,
            not one. No act name is asserted (`mark(true)` with no `act` arg): "assess a
            skill" is not yet in the Authority's closed act vocabulary (D3), and inventing one
            for this alone is a bigger contract change than this fix warrants. */}
        <button
          onClick={() => setOpen(true)}
          className="h-10 px-4 rounded-lg bg-sky-500/25 text-sky-50 text-sm font-bold hover:bg-sky-500/35 transition-colors shrink-0"
          {...mark(true)}
        >
          {progress?.answered ? "Continue check" : "Start check"}
        </button>
      </div>
    )
  }

  const item = answered?.item ?? plan.next_item!
  const current = answered ? answered.current : plan.current
  const result = answered?.result
  const settled = result?.skill_result
  const finished = plan.status !== "in_progress"
  return (
    <div
      className="rounded-xl border border-sky-500/25 bg-[#18221d] p-4 sm:p-5 flex flex-col gap-4 min-h-[30rem] sm:min-h-[28rem] animate-rise"
      data-testid="diagnostic-question"
    >
      <div className="space-y-2">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold text-on-surface">{current?.skill_name ?? "Skill check"}</h2>
            {current && (
              <p className="text-xs text-on-surface-variant mt-0.5">
                Question {current.question_number} of up to {current.questions_max} on this skill
              </p>
            )}
          </div>
          <button
            onClick={() => { setOpen(false); next() }}
            className="text-on-surface-variant hover:text-on-surface transition-colors shrink-0"
            aria-label="Close. Your answers are saved."
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        {progress && (
          <>
            <div className="h-1.5 rounded-full bg-surface-container-highest overflow-hidden" aria-hidden>
              <div className="h-full rounded-full bg-sky-400 transition-[width] duration-500 ease-out"
                style={{ width: `${(100 * progress.answered) / Math.max(1, progress.answered + progress.left_max)}%` }} />
            </div>
            <p className="text-xs text-on-surface-variant" data-testid="diagnostic-progress">
              {progress.skills_done} of {progress.skills_total} skill{progress.skills_total === 1 ? "" : "s"} checked
              {" · "}{progress.correct} of {progress.answered} right
              {" · "}{finished ? "No questions left" : `${questionRange(progress.left_min, progress.left_max)} left`}
            </p>
          </>
        )}
      </div>

      {error && <p role="alert" className="text-sm text-red-400">{error}</p>}

      <div key={item.exercise_id} className="space-y-4 animate-fade">
        <div>
          <QuestionText className="text-sm text-on-surface">{item.question}</QuestionText>
        </div>

        <div className="grid grid-cols-1 gap-2">
          {item.options.map((opt) => {
            const right = result && sameAnswer(opt, result.correct_answer)
            const wrong = result && !result.is_correct && opt === answered?.choice
            return (
              <button
                key={opt}
                onClick={() => answer(opt)}
                disabled={busy || !!result}
                className={`flex items-center gap-3 text-left px-3 py-2.5 rounded-lg border text-sm text-on-surface transition-colors duration-200 ${
                  right ? "border-emerald-400/50 bg-emerald-400/10"
                    : wrong ? "border-red-400/50 bg-red-400/10"
                      : result ? "border-[#3a4a40]/30 opacity-60"
                        : "border-[#3a4a40]/30 hover:border-primary/40 hover:bg-[#1d2a23] disabled:opacity-50"
                }`}
              >
                <span className="min-w-0 flex-1"><OptionText>{opt}</OptionText></span>
                {right && <CheckCircle2 aria-label="Right answer" className="w-4 h-4 shrink-0 text-emerald-300" />}
                {wrong && <XCircle aria-label="Your answer" className="w-4 h-4 shrink-0 text-red-300" />}
              </button>
            )
          })}
        </div>
      </div>

      <div
        className={`grid transition-[grid-template-rows,opacity] duration-300 ease-out ${
          result ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0"
        }`}
      >
        <div className="overflow-hidden">
          {result && (
            <div role="status" data-testid="diagnostic-feedback" className="rounded-lg border border-[#3a4a40]/30 bg-[#0f1714] p-3 space-y-2 animate-fade">
              <p className={`text-sm font-bold ${result.is_correct ? "text-emerald-300" : "text-on-surface"}`}>
                {result.is_correct ? "Right." : answered?.choice === null ? "No problem. The right answer is marked above." : "Not quite. The right answer is marked above."}
              </p>
              {result.solution && <QuestionText className="text-sm text-on-surface-variant">{result.solution}</QuestionText>}
              {settled && (
                <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 pt-2 border-t border-[#3a4a40]/30">
                  <SkillVerdict result={settled} />
                  <p className="text-sm text-on-surface">{settled.skill_name}: {planEffect(settled)}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="mt-auto min-h-[2.75rem] flex items-center">
        {!result ? (
          <button
            onClick={() => answer(null)}
            disabled={busy}
            className="inline-flex items-center gap-2 min-h-11 px-3 rounded-lg text-sm font-semibold text-on-surface-variant hover:text-on-surface transition-colors disabled:opacity-50"
          >
            {busy && <Loader2 className="w-4 h-4 animate-spin" />} I don&apos;t know this
          </button>
        ) : (
          <button
            onClick={next}
            autoFocus
            className="min-h-11 px-4 inline-flex items-center gap-2 rounded-lg bg-sky-500/25 text-sky-50 text-sm font-bold hover:bg-sky-500/35 transition-colors animate-fade"
          >
            {finished ? "See the summary" : "Next question"} <ArrowRight className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  )
}

const sameAnswer = (a: string, b: string | null) => a.trim().toLowerCase() === (b ?? "").trim().toLowerCase()

/** "4 to 6 questions": how many are left depends on the answers. */
function questionRange(min: number, max: number): string {
  if (min === max) return `${max} question${max === 1 ? "" : "s"}`
  return `${min} to ${max} questions`
}

/** "A", "A and B", "A, B and 2 more" — a short list a learner can read in one go. */
function nameList(names: string[]): string {
  if (names.length <= 1) return names[0] ?? ""
  if (names.length <= 3) return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`
  return `${names.slice(0, 2).join(", ")} and ${names.length - 2} more`
}
