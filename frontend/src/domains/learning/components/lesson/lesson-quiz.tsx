/*
 * Praxis924 — screen 4 of a lesson: the quiz, one question at a time.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useMemo, useState } from "react"
import Link from "next/link"
import { ArrowLeft, ChevronRight } from "lucide-react"
import type { LearnerLesson } from "@/domains/curriculum/api/content-service"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { FINISH, JOURNEY_ACTS, LUCY_QUIZ, QUIZ_NAV, QUIZ_REVIEW } from "@/domains/mentor/lib/lucy-voice"
import { useLucyStore } from "@/domains/mentor/store/use-lucy-store"
import { extractError } from "@/shared/api/errors"
import { isPrimary, mark } from "../../api/journey-service"
import { progressService, stateAtLeast } from "../../api/progress-service"
import type { LessonProgressData } from "../../hooks/use-lesson-progress"
import { ExerciseItem } from "../exercise-item"
import { FinishLayer } from "../finish-layer"
import { LOUD, QUIET } from "./lesson-step-footer"

const GRADEABLE = new Set(["mcq", "fill_blank"])

/** Mount it only once `progress.ready`: which questions it asks, and where it starts, are
 *  settled from the first render and must not move under the learner. */
export function LessonQuiz({
  lesson, lessonId, progress, onShowResult, footer,
}: {
  lesson: LearnerLesson
  lessonId: string
  progress: LessonProgressData
  onShowResult: () => void
  /** Shown after the last question. */
  footer: React.ReactNode
}) {
  const { state, priors, refresh, setState } = progress
  const action = state?.next_action

  const questions = lesson.exercises
  const gradeable = useMemo(() => lesson.exercises.filter((e) => GRADEABLE.has(e.exercise_type)), [lesson])

  const wrong = lesson.exercises
    .map((ex) => ({ ex, prior: priors[ex.id] }))
    .filter((x) => x.prior && !x.prior.is_correct)
  const reviewPending = wrong.length > 0
    && stateAtLeast(state?.state, "quiz_done") && !stateAtLeast(state?.state, "reviewed")

  // Pick up at the first unanswered question. With none left: at the review if it is waiting on
  // the end panel (`cursor === questions.length`), else at question 1 to look back over the answers.
  const firstOpen = () => {
    const i = questions.findIndex((e) => GRADEABLE.has(e.exercise_type) && !priors[e.id])
    return i >= 0 ? i : reviewPending ? questions.length : 0
  }
  const [cursor, setCursor] = useState(firstOpen)
  const atEnd = cursor >= questions.length
  const current = questions[cursor]
  const lastIndex = questions.length - 1

  // Owner ruling (2026-08-08): the finish moment opens when the learner presses Finish, never
  // because the last answer was saved. It needs both, in either order: a quick learner can press
  // Finish before the save returns. Completing is a crossing, so a later visit stays quiet.
  const [justCompleted, setJustCompleted] = useState(false)
  const [finishOpen, setFinishOpen] = useState(false)
  useEffect(() => {
    if (!justCompleted || !atEnd) return
    setJustCompleted(false)
    setFinishOpen(true)
  }, [justCompleted, atEnd])

  // Answering is work: Lucy does not speak first here, as in the practice workspace.
  useEffect(() => {
    const { setSurface } = useLucyStore.getState()
    setSurface("task")
    return () => setSurface("boundary")
  }, [])

  const onRecorded = () => {
    refresh().then((r) => { if (r.quizCompleted) setJustCompleted(true) }).catch(() => {})
  }

  const answered = gradeable.filter((e) => priors[e.id]).length
  const improved = Object.values(priors).some((p) => p.attempts > 1 && p.is_correct)
  const takingQuiz = isPrimary(action, "take_quiz")

  const [reviewError, setReviewError] = useState<string | null>(null)
  const reviewed = () =>
    progressService.quizReviewComplete(lessonId).then(setState)
      .catch((e) => setReviewError(extractError(e, "Couldn't save your review. Please try again.")))

  if (lesson.exercises.length === 0) {
    return (
      <div className="space-y-6">
        <p className="text-sm text-on-surface-variant">This lesson has no quiz.</p>
        {footer}
      </div>
    )
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-on-surface">Quiz</h2>
          <p className="mt-1 text-sm text-on-surface-variant">
            Your first answer to each question makes your score. You can try again after that.
          </p>
        </div>
        {gradeable.length > 0 && (
          <div className="flex shrink-0 items-center gap-2">
            <div className="h-1.5 w-32 overflow-hidden rounded-full bg-[#233029]">
              <div className="h-full bg-primary transition-all duration-300" style={{ width: `${(answered / gradeable.length) * 100}%` }} />
            </div>
            <span className="text-xs tabular-nums text-on-surface-variant">{answered}/{gradeable.length}</span>
          </div>
        )}
      </div>

      {!atEnd && current && (
        <>
          <div className="flex items-center justify-between gap-3">
            <p className="text-xs font-bold tabular-nums text-primary">
              {QUIZ_NAV.position(cursor + 1, questions.length)}
            </p>
            {/* Help before a guess, not only after a miss: a guess spoils the score. */}
            <Link
              href={`/chat?lesson_id=${lessonId}&from=practice`}
              title={LUCY_QUIZ.stuckHint}
              className="inline-flex min-h-11 shrink-0 items-center gap-1.5 text-xs text-on-surface-variant transition-colors hover:text-primary"
            >
              <LucyFace size="xs" /> {LUCY_QUIZ.stuck}
            </Link>
          </div>
          <ExerciseItem
            key={current.id}
            ex={current}
            index={cursor + 1}
            lessonId={lessonId}
            onRecorded={onRecorded}
            variant="modal"
            prior={priors[current.id] ?? null}
            askLucyReturn="&from=practice"
            stagger={false}
            layout="split"
          />
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setCursor(cursor - 1)}
              disabled={cursor === 0}
              aria-label={QUIZ_NAV.prev}
              className={`${QUIET} disabled:opacity-30`}
            >
              <ArrowLeft className="h-4 w-4" />
              <span className="hidden sm:inline">{QUIZ_NAV.prev}</span>
            </button>
            <button type="button" onClick={() => setCursor(cursor + 1)} {...mark(takingQuiz, "take_quiz")} className={`${LOUD} flex-1`}>
              {cursor === lastIndex ? QUIZ_NAV.last : QUIZ_NAV.next}
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </>
      )}

      {atEnd && (
        <div className="space-y-5">
          {answered < gradeable.length ? (
            <div className="space-y-3">
              <p className="text-sm text-on-surface-variant">{QUIZ_NAV.unanswered(gradeable.length - answered)}</p>
              <button type="button" onClick={() => setCursor(firstOpen())} {...mark(takingQuiz, "take_quiz")} className={LOUD}>
                <ArrowLeft className="h-4 w-4" /> {QUIZ_NAV.backToQuestions}
              </button>
            </div>
          ) : (
            <>
              <p className="text-sm text-on-surface">You have answered every question.</p>
              {questions.length > 0 && (
                <button type="button" onClick={() => setCursor(0)} className={QUIET}>
                  <ArrowLeft className="h-4 w-4" /> {QUIZ_NAV.backToQuestions}
                </button>
              )}
            </>
          )}
          {reviewPending && (
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/5 px-4 py-3">
              <span className="min-w-[12rem] flex-1 text-sm text-on-surface-variant">{QUIZ_REVIEW.note(wrong.length)}</span>
              <button type="button" onClick={() => setFinishOpen(true)} {...mark(isPrimary(action, "review_answers"), "review_answers")} className={LOUD}>
                {QUIZ_REVIEW.cta}
              </button>
            </div>
          )}
          {reviewError && <p role="alert" className="text-sm text-amber-300">{reviewError}</p>}
          {footer}
        </div>
      )}

      {finishOpen && (
        <FinishLayer
          open
          onClose={() => setFinishOpen(false)}
          lessonId={lessonId}
          correct={gradeable.filter((e) => priors[e.id]?.is_correct).length}
          total={gradeable.length}
          improved={improved}
          wrong={wrong}
          onReviewComplete={reviewed}
          // A failed review save leaves the act on review: close, so its button is there to retry.
          next={isPrimary(action, "review_answers")
            ? { label: JOURNEY_ACTS.review_answers.cta, onGo: () => setFinishOpen(false) }
            : { label: FINISH.ctaResult, onGo: () => { setFinishOpen(false); onShowResult() } }}
        />
      )}
    </div>
  )
}
