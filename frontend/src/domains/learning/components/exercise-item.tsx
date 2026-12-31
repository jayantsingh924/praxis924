/*
 * Praxis924 — interactive exercise renderer (MCQ / fill-in-the-blank / calculation).
 * Shared by the lesson viewer and the full-screen practice workspace.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { OptionText, QuestionText } from "@/shared/ui/markdown/question-text"
import { useState } from "react"
import Link from "next/link"
import { CheckCircle2, XCircle, Eye, PenLine, RotateCcw } from "lucide-react"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { LUCY_QUIZ } from "@/domains/mentor/lib/lucy-voice"
import { Exercise } from "@/domains/curriculum/types"
import { progressService } from "../api/progress-service"
import type { PriorAttempt } from "../api/progress-service"
import { timeAgo } from "@/shared/ui/chat-avatar"
import { enqueueAttempt } from "../api/offline-queue"
import { Modal } from "@/shared/ui/modal"
import { extractError } from "@/shared/api/errors"

const EX_LABELS: Record<string, string> = {
  mcq: "Multiple Choice",
  fill_blank: "Fill in the Blank",
  calculation: "Calculation",
}

/** The graded outcome of a typed answer — identical in the card and in the
 * practice modal, so it lives in one place. */
function AnswerFeedback({
  ex, typed, isCorrect,
}: {
  ex: Exercise
  typed: string
  isCorrect: (val: string) => boolean
}) {
  const attempted = typed.trim().length > 0
  return (
    <div className="text-sm text-on-surface-variant border-t border-[#3a4a40]/20 pt-2">
      {attempted && (
        <p className={isCorrect(typed) ? "text-emerald-300 font-medium" : "text-red-300 font-medium"}>
          {isCorrect(typed) ? "Correct!" : `Not quite — you answered "${typed.trim()}".`}
        </p>
      )}
      {ex.answer && <p className="text-emerald-300 mt-1">Answer: <OptionText>{ex.answer}</OptionText></p>}
      {ex.solution && <QuestionText className="mt-1">{`💡 ${ex.solution}`}</QuestionText>}
    </div>
  )
}

/** Fisher-Yates — options are stored in a fixed DB order, so without this the correct
 * answer sits in the same position every time the learner sees the question (revisits,
 * review queue, retries), letting them memorize a slot instead of the content. */
function shuffle<T>(arr: T[]): T[] {
  const out = [...arr]
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

export function ExerciseItem({
  ex,
  index,
  lessonId,
  onAnswered,
  onRecorded,
  variant = "inline",
  prior = null,
  askLucyReturn,
  stagger = true,
  layout = "stacked",
  recall = false,
}: {
  ex: Exercise
  index: number
  lessonId: string
  /** Where an "Ask Lucy" link from THIS instance should send the learner back to.
   *  Required from the host, never guessed here: this component renders in the
   *  lesson's checkpoint overlay AND in the practice workspace, and hard-coding
   *  `from=practice` here sent a learner who asked Lucy mid-lesson to the practice
   *  page instead of back to their checkpoint (found in real use, 2026-08-07).
   *  A shared component does not know where it is; its host does. */
  askLucyReturn?: string
  /** Fired once, when the learner gives a definitive answer (MCQ pick / fill-blank check).
   *  IMMEDIATE — for in-session UI only. The attempt is not on the server yet. */
  onAnswered?: (exerciseId: string, correct: boolean) => void
  /**
   * Fired once the attempt is PERSISTED. Anything that re-reads server-derived
   * truth (the completion ladder, the attempts read path) must use this, not
   * `onAnswered`: re-deriving before the POST lands reads the state as it was
   * BEFORE this answer, so a ladder crossing is missed entirely — which is
   * exactly how the finish moment failed to fire (caught by the learner demo,
   * 2026-07-31). Not fired when the attempt was queued offline: nothing was
   * persisted, so there is nothing new to derive from.
   */
  onRecorded?: (exerciseId: string, correct: boolean) => void
  /**
   * "inline"  — the typed-answer box sits in the card (lesson viewer).
   * "modal"   — the card shows a button that opens a focused answering modal
   *             (the practice workspace). Only affects fill_blank/calculation;
   *             MCQ options are already full-width buttons and read fine as-is.
   */
  variant?: "inline" | "modal"
  /**
   * Step 2 (contract D5) — the learner's last attempt at THIS exercise, from the
   * server. Its presence is what turns a revisit from a blank slate into "you
   * answered this before". A `stale` attempt (question regenerated since) is
   * deliberately NOT restored: painting an old answer onto a question the
   * learner never saw is worse than admitting the record moved on.
   */
  prior?: PriorAttempt | null
  /**
   * D22 — the rise animation is staggered by `index` so a LIST of cards cascades
   * in. A stepper shows one card at a time, where that same delay reads as the
   * question being slow to arrive (question 8 would wait 420ms). Presentation
   * only: pass `false` when this card is the only one on screen.
   */
  stagger?: boolean
  /**
   * "stacked" — feedback appears under the options, in flow (lesson viewer, checkpoint).
   *             This is the frozen 2C layout; it must render exactly as it always has.
   * "split"   — the practice stepper. Question + options hold a stable left column and the
   *             explanation lands in a reserved right panel, so answering never pushes the
   *             card (and the Next control) down the screen. On a phone the panel is a pinned
   *             bottom sheet, with a matching spacer so it covers nothing.
   */
  layout?: "stacked" | "split"
  /** The quick recall under a lesson: the answer is not part of the quiz, and the verdict and
   *  its explanation appear at once, right or wrong. */
  recall?: boolean
}) {
  const restorable = prior && !prior.stale && prior.answer !== null
  const [picked, setPicked] = useState<string | null>(
    restorable && ex.exercise_type === "mcq" ? prior!.answer : null,
  )
  // The picked option's ORIGINAL index — unknown for a restored attempt (only
  // its text survives from the server), which is fine: `restoredOutcome` below
  // already carries the server's verdict for that case and never falls through
  // to index-based grading.
  const [pickedIndex, setPickedIndex] = useState<number | null>(null)
  const [revealed, setRevealed] = useState(!!restorable)
  const [typed, setTyped] = useState(restorable && ex.exercise_type !== "mcq" ? prior!.answer! : "")
  // Restored attempts start `recorded` so a revisit never double-records the
  // same answer — "Answer again" clears it, which is how a NEW attempt (and the
  // state machine's `practiced` rung) stays reachable.
  const [recorded, setRecorded] = useState(!!restorable)
  const [answerOpen, setAnswerOpen] = useState(false)
  // Set once the attempt is recorded and wrong — powers the "Ask Lucy about
  // this" entry point (error-correction grounding is per-message, keyed off
  // this specific attempt id).
  const [saveError, setSaveError] = useState<string | null>(null)
  const [wrongAttemptId, setWrongAttemptId] = useState<string | null>(
    restorable && !prior!.is_correct ? prior!.attempt_id : null,
  )
  // Unanswered questions shuffle (so the correct answer isn't memorised by slot);
  // a RESTORED one keeps the stored order, because re-ordering a question the
  // learner already answered makes it read as a different question.
  //
  // Each entry carries its ORIGINAL index alongside the (possibly localized)
  // text, so a shuffle never separates a translated option from the position
  // `correct_option_index` refers to (learner-language feature, Phase 2 finding).
  const [shuffledOptions] = useState<{ text: string; origIndex: number }[]>(() => {
    if (!ex.options) return []
    const indexed = ex.options.map((text, origIndex) => ({ text, origIndex }))
    return restorable ? indexed : shuffle(indexed)
  })

  /** True MCQ grading by POSITION (server-computed, from canonical English text)
   *  when available — string comparison against `ex.answer` breaks the instant
   *  the displayed option text is a translation and `ex.answer` isn't. Falls
   *  back to `isCorrect(text)` for legacy/malformed rows with no computed index. */
  const isCorrectOption = (text: string, origIndex: number) =>
    ex.exercise_type === "mcq" && ex.correct_option_index != null
      ? origIndex === ex.correct_option_index
      : isCorrect(text)

  // The SERVER's verdict for a restored attempt. The card must not re-grade an
  // answer the backend already recorded — if the two ever disagreed (whitespace,
  // casing, an edited option), the learner would see a verdict that contradicts
  // their own evidence. Cleared by "Answer again", after which the fresh pick is
  // graded normally.
  const [restoredOutcome, setRestoredOutcome] = useState<boolean | null>(
    restorable ? prior!.is_correct : null,
  )

  /**
   * D23 — the verdict of the attempt recorded in THIS sitting.
   *
   * `restoredOutcome` answers the same question for an attempt hydrated from the server, and
   * that asymmetry was the whole gap: retry ("Answer again") only ever rendered under
   * `restorable`, so a learner who answered wrong right here had every option disabled and no
   * way back in — they had to leave the page and return so the attempt came back as a *prior*.
   * Seeded from the prior so a restored-and-wrong attempt keeps its retry, then overwritten by
   * the SERVER's verdict once the attempt lands (the client's grading is provisional).
   */
  const [attemptOutcome, setAttemptOutcome] = useState<boolean | null>(
    restorable ? prior!.is_correct : null,
  )

  // Fixed at mount: the host re-reads `prior` after every answer, and dropping this line then
  // would move the options under the learner's finger.
  const [openedStale] = useState(!!prior?.stale)

  /** Clear the answer so the learner can attempt it again for real. Unlimited by ruling
   *  (owner, 2026-08-08): the backend already records repeat attempts, and each retry stays
   *  an ordinary new attempt in the existing evidence stream — no cap, no special-casing. */
  const answerAgain = () => {
    setPicked(null)
    setPickedIndex(null)
    setRevealed(false)
    setTyped("")
    setRecorded(false)
    setWrongAttemptId(null)
    setRestoredOutcome(null)
    setAttemptOutcome(null)
    setSaveError(null)
  }

  const isTyped = ex.exercise_type === "fill_blank" || ex.exercise_type === "calculation"

  const isCorrect = (val: string) => {
    const answer = (ex.answer || "").trim()
    if (!answer) return false
    if (val.trim().toLowerCase() === answer.toLowerCase()) return true

    // NUMERIC TOLERANCE IS FOR TYPED ANSWERS ONLY — never for MCQ.
    //
    // It exists so a correct-but-rounded calculation still counts (learner types 0.97,
    // the stored answer is 0.9746). Applied to multiple choice it was a grading bug, not
    // a leniency: an MCQ's options are AUTHORED to be distinct, so any two that fall
    // within 1% of each other are distinct on purpose. With the answer `5.0`, the options
    // `5` and `5.00` both parsed to 5 and were marked correct alongside it — three green
    // ticks on one question. The server marks by the same rule (answer_marking.py), so a
    // change here needs the same change there or the screen will contradict the score.
    //
    // The lessons where this fires are precisely the ones about int vs float, where
    // `5 != 5.0` IS the question. Leniency there teaches the opposite of the lesson.
    if (!isTyped) return false

    const parseNum = (s: string) => parseFloat(s.replace(/[^0-9.eE+-]/g, ""))
    const na = parseNum(val)
    const nb = parseNum(answer)
    if (Number.isFinite(na) && Number.isFinite(nb)) {
      const tol = Math.max(1e-6, Math.abs(nb) * 0.01) // within 1%
      return Math.abs(na - nb) <= tol
    }
    return false
  }
  const canSubmit = !revealed && typed.trim().length > 0

  /** Commit the typed answer: grade it, record the attempt, reveal the outcome. */
  const submitAnswer = () => {
    if (!canSubmit) return
    setRevealed(true)
    recordOnce(isCorrect(typed), typed)
  }

  // Record the first definitive answer for this exercise (MCQ pick / fill-blank check).
  const recordOnce = (correct: boolean, answer: string, optionIndex: number | null = null) => {
    if (recorded) return
    setRecorded(true)
    setAttemptOutcome(correct) // provisional; the server's verdict replaces it below
    onAnswered?.(ex.id, correct)
    const submission = {
      exerciseId: ex.id, lessonId, answer, optionIndex, contentVersion: ex.content_version ?? null, recall,
    }
    progressService.recordAttempt(submission)
      .then(({ attemptId, isCorrect: recordedCorrect }) => {
        setAttemptOutcome(recordedCorrect)
        if (!recordedCorrect) setWrongAttemptId(attemptId)
        // Now — and only now — server-derived truth reflects this answer.
        onRecorded?.(ex.id, recordedCorrect)
      })
      .catch((err) => {
        // No `response` means the request never reached the server (offline) —
        // queue it for replay instead of silently dropping the attempt. A real
        // server error has to be said: this answer is on screen but not in the score.
        if (!err?.response) enqueueAttempt(submission).catch(() => {})
        else setSaveError(extractError(err, "Your answer couldn't be saved. Please reload and try again."))
      })
  }

  const split = layout === "split"

  /**
   * Everything that appears BECAUSE the learner answered. Built once and placed by layout —
   * in flow for "stacked" (unchanged), in the reserved panel for "split". Extracting it is
   * what stops the explanation from pushing the options (and the Next control) down the page.
   */
  const mcqOutcome = picked
    ? (restoredOutcome ?? (pickedIndex != null ? isCorrectOption(picked, pickedIndex) : isCorrect(picked)))
    : null

  const feedbackNode = (
    <>
      {saveError && <p role="alert" className="text-sm text-amber-300">{saveError}</p>}
      {/* The verdict, stated once. In "split" this is the panel's lead — a correct answer gets
          feedback too, not just a wrong one, so the panel is never empty after answering. */}
      {(split || recall) && picked && ex.exercise_type === "mcq" && (
        <p className={`flex items-center gap-1.5 text-sm font-bold ${mcqOutcome ? "text-emerald-300" : "text-red-300"}`}>
          {mcqOutcome ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <XCircle className="w-4 h-4 shrink-0" />}
          {mcqOutcome ? "Correct!" : "Not quite."}
        </p>
      )}

      {/* MCQ explanation (the correct option is already highlighted in the options list). */}
      {picked && ex.exercise_type === "mcq" && (ex.solution || ex.answer) && (
        <div>
          {!revealed ? (
            <button
              onClick={() => setRevealed(true)}
              className="inline-flex items-center gap-1.5 text-xs text-primary hover:underline"
            >
              <Eye className="w-3.5 h-3.5" /> Show explanation
            </button>
          ) : (
            <div className="text-sm text-on-surface-variant space-y-1.5">
              {(split || recall) && (
                <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant/60">
                  Why this is right
                </p>
              )}
              {/* Lesson v2: a miss is met by the MENTOR, not by an answer key. Her lead line
                  frames the explanation as diagnosis of the mistake — object: the work,
                  never the learner (A3). */}
              {!mcqOutcome && (
                <p className="flex items-start gap-1.5 text-primary/90">
                  {/* ONE FACE PER BLOCK: her face lands on the Ask Lucy action below, so this
                      lead takes the neutral glyph. */}
                  <span aria-hidden className="shrink-0">💡</span>
                  <span>{LUCY_QUIZ.wrongLead}</span>
                </p>
              )}
              {ex.solution && <QuestionText>{ex.solution}</QuestionText>}
            </div>
          )}
        </div>
      )}

      {/* D23 — retry, in session. Offered only after a WRONG recorded attempt: re-opening a
          question the learner already got right invites answer-churn for no learning. */}
      {recorded && attemptOutcome === false && (
        <button
          type="button"
          onClick={answerAgain}
          className="inline-flex items-center justify-center gap-1.5 min-h-11 px-3.5 rounded-xl border border-primary/30 bg-primary/10 text-primary text-sm font-bold hover:bg-primary/20 transition-colors"
        >
          <RotateCcw className="w-4 h-4" /> {LUCY_QUIZ.answerAgain}
        </button>
      )}

      {wrongAttemptId && (
        // `Link`, not a raw anchor: a bare href hard-navigates, which tears down the
        // workspace and re-boots the app to reach a route that is already loaded.
        <Link
          href={`/chat?lesson_id=${lessonId}&exercise_attempt_id=${wrongAttemptId}${askLucyReturn ?? ""}`}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary hover:underline"
        >
          <LucyFace size="xs" /> Ask Lucy about this
        </Link>
      )}
    </>
  )

  /** True once there is something for the panel to hold. Drives the mobile sheet, and the
   *  desktop panel's placeholder — the column itself is always rendered, so its width never
   *  changes and the left column never reflows. */
  const hasFeedback = Boolean(
    saveError ||
    (picked && ex.exercise_type === "mcq") ||
    (recorded && attemptOutcome === false) ||
    wrongAttemptId,
  )

  /** The right-hand panel (desktop) / bottom sheet (mobile). Always RENDERED on desktop, even
   *  when empty — a column that appears on answering would reflow the options, which is the
   *  entire bug this layout exists to remove. */
  const feedbackPanel = (
    <div className="space-y-3">
      <p className="text-[10px] font-bold uppercase tracking-widest text-primary/80">Feedback</p>
      {hasFeedback ? (
        feedbackNode
      ) : (
        <p className="text-xs text-on-surface-variant/60">Answer to see the explanation.</p>
      )}
    </div>
  )

  return (
    <div style={stagger ? { animationDelay: `${(index - 1) * 60}ms` } : undefined} className="animate-rise lift bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/25">
      {/* Two columns in "split", one in "stacked". `items-start` keeps the panel from
          stretching to the options' height; `min-w-0` lets the left column actually shrink
          instead of forcing the grid wider than the card. */}
      <div className={split ? "lg:grid lg:grid-cols-[minmax(0,1fr)_20rem] lg:gap-6 lg:items-start" : undefined}>
      <div className={split ? "min-w-0" : undefined}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-primary/15 text-primary font-bold">
          {EX_LABELS[ex.exercise_type] || ex.exercise_type}
        </span>
        <span className="text-xs text-on-surface-variant">#{index}</span>
      </div>
      <QuestionText className="text-on-surface font-medium">{ex.question}</QuestionText>

      {/* Step 2 — the platform remembering, said plainly. Restored answers get
          their history line + a way back in; a stale record says so honestly
          rather than pretending the old answer still applies. */}
      {/* Only for an answer from an EARLIER visit. The host re-reads `prior` after each new
          answer, so testing `recorded` here pushed the options down as soon as it was saved. */}
      {restorable && restoredOutcome !== null && (
        <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-on-surface-variant/70">
          <span>
            {LUCY_QUIZ.priorAnswer(prior!.is_correct, timeAgo(prior!.created_at))}
            {prior!.attempts > 1 ? LUCY_QUIZ.priorAttemptCount(prior!.attempts) : ""}
          </span>
          <button
            type="button"
            onClick={answerAgain}
            className="font-semibold text-primary/80 hover:text-primary transition-colors"
          >
            {LUCY_QUIZ.answerAgain}
          </button>
        </p>
      )}
      {openedStale && (
        <p className="mt-2 text-[11px] text-on-surface-variant/60">{LUCY_QUIZ.priorStale}</p>
      )}

      {/* MCQ */}
      {ex.exercise_type === "mcq" && ex.options && ex.options.length > 0 && (
        <ul className="mt-4 space-y-2">
          {shuffledOptions.map(({ text: o, origIndex }, idx) => {
            const chosen = picked === o
            const correct = isCorrectOption(o, origIndex)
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
                  onClick={() => { if (!picked) { setPicked(o); setPickedIndex(origIndex); recordOnce(correct, o, origIndex); if (!correct || recall) setRevealed(true) } }}
                  // A disabled button drops the keyboard back to the top of the page.
                  disabled={!!picked && !recall}
                  aria-disabled={!!picked}
                  className={`group w-full text-left text-sm px-3 py-2.5 rounded-xl border transition-all duration-150 flex items-center gap-3 ${picked ? "cursor-default" : "active:scale-[0.99]"} ${cls}`}
                >
                  <span className={`shrink-0 w-6 h-6 rounded-md grid place-items-center text-xs font-bold transition-colors ${badge}`}>{letter}</span>
                  <span className="flex-1 min-w-0 text-on-surface"><OptionText>{o}</OptionText></span>
                  {picked && correct && <CheckCircle2 className="w-4 h-4 text-emerald-300 shrink-0" />}
                  {picked && chosen && !correct && <XCircle className="w-4 h-4 text-red-300 shrink-0" />}
                </button>
              </li>
            )
          })}
        </ul>
      )}

      {/* Fill in the blank & Calculation — the learner types an answer, checks it,
          and can reveal the worked solution. (Calculation used to only "Show solution"
          with no way to actually attempt it — that made it not a real exercise.) */}
      {isTyped && variant === "inline" && (
        <div className="mt-3 space-y-2">
          <div className="flex gap-2">
            <input
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && canSubmit) submitAnswer() }}
              disabled={revealed}
              placeholder={ex.exercise_type === "calculation" ? "Your answer (e.g. a number)" : "Your answer"}
              className="flex-1 min-w-0 h-10 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 disabled:opacity-60"
            />
            {/* disabled until something is typed: this used to fire on an empty
                box and just reveal the answer, which made "Check" and "Show
                answer" the same button wearing two labels. */}
            <button
              onClick={submitAnswer}
              disabled={!canSubmit}
              className="shrink-0 px-3 h-10 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-40"
            >
              Check
            </button>
          </div>
          {!revealed ? (
            <button
              onClick={() => setRevealed(true)}
              className="inline-flex items-center gap-1.5 text-xs text-on-surface-variant hover:text-primary transition-colors"
            >
              <Eye className="w-3.5 h-3.5" /> Show {ex.exercise_type === "calculation" ? "solution" : "answer"}
            </button>
          ) : (
            <AnswerFeedback ex={ex} typed={typed} isCorrect={isCorrect} />
          )}
        </div>
      )}

      {/* Practice workspace: the same question, answered in a focused modal —
          a ~250px input wedged next to a Check button is a poor place to work
          out a calculation on a phone. The card keeps the outcome so the list
          still reads as a progress checklist. */}
      {isTyped && variant === "modal" && (
        <div className="mt-3">
          {!revealed ? (
            <button
              onClick={() => setAnswerOpen(true)}
              className="w-full inline-flex items-center justify-center gap-2 min-h-11 px-4 rounded-xl border border-primary/30 bg-primary/10 text-primary text-sm font-bold hover:bg-primary/20 transition-colors"
            >
              <PenLine className="w-4 h-4" /> Answer this
            </button>
          ) : (
            <AnswerFeedback ex={ex} typed={typed} isCorrect={isCorrect} />
          )}
        </div>
      )}

      {isTyped && variant === "modal" && answerOpen && (
        <Modal
          onClose={() => setAnswerOpen(false)}
          title={EX_LABELS[ex.exercise_type] || ex.exercise_type}
          icon={<PenLine className="w-4 h-4 text-primary shrink-0" />}
          maxWidthClass="max-w-lg"
          footer={
            revealed ? (
              <button
                onClick={() => setAnswerOpen(false)}
                className="w-full min-h-11 rounded-xl bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors"
              >
                Done
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setRevealed(true)}
                  className="inline-flex items-center justify-center gap-1.5 min-h-11 px-3 rounded-xl text-xs text-on-surface-variant hover:text-primary transition-colors shrink-0"
                >
                  <Eye className="w-3.5 h-3.5" /> Reveal
                </button>
                <button
                  onClick={submitAnswer}
                  disabled={!canSubmit}
                  className="flex-1 min-h-11 rounded-xl bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors disabled:opacity-40"
                >
                  Check answer
                </button>
              </div>
            )
          }
        >
          <QuestionText className="text-on-surface font-medium">{ex.question}</QuestionText>
          {!revealed ? (
            <input
              autoFocus
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && canSubmit) submitAnswer() }}
              placeholder={ex.exercise_type === "calculation" ? "e.g. 0.97" : "Type your answer"}
              className="mt-4 w-full h-12 bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
            />
          ) : (
            <div className="mt-4">
              <AnswerFeedback ex={ex} typed={typed} isCorrect={isCorrect} />
            </div>
          )}
        </Modal>
      )}

      {/* STACKED keeps the original in-flow placement, unchanged. */}
      {!split && <div role={recall ? "status" : undefined} className="mt-3 space-y-3">{feedbackNode}</div>}

      </div>{/* /left column */}

      {/* SPLIT · desktop — the reserved panel. `sticky` so a long explanation stays with the
          question while the left column scrolls. */}
      {split && (
        <aside data-feedback-panel className="hidden lg:block lg:sticky lg:top-2 rounded-xl border border-[#3a4a40]/25 bg-[#0f1714]/60 p-4">
          {feedbackPanel}
        </aside>
      )}
      </div>{/* /grid */}

      {/* SPLIT · below lg the panel follows the options. On a phone it is a sheet pinned above
          the app's bottom navigation (4rem), plus a
          spacer of the same order of height INSIDE the card so the sheet covers neither the
          rest of the card nor the stepper's Previous/Next row beneath it. The sheet is
          deliberately NOT a <Modal>: it must not trap focus or lock scrolling — the learner
          reads the explanation and the options at the same time. */}
      {split && hasFeedback && (
        <>
          {/* Matches the sheet's max height exactly — a shorter spacer would let a tall
              explanation cover the stepper's Previous/Next row. */}
          <div aria-hidden className="md:hidden h-[45vh]" />
          <div
            data-feedback-panel
            className="lg:hidden border-t border-[#3a4a40]/40 md:mt-4 md:pt-3 max-md:fixed max-md:inset-x-0 max-md:z-40 max-md:bottom-[calc(4rem+env(safe-area-inset-bottom))] max-md:bg-[#18221d] max-md:shadow-[0_-8px_24px_rgba(0,0,0,0.45)] max-md:max-h-[45vh] max-md:overflow-y-auto max-md:px-4 max-md:py-3"
          >
            {feedbackPanel}
          </div>
        </>
      )}
    </div>
  )
}
