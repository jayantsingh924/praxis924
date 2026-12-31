/*
 * Praxis924 — screen 5 of a lesson: how the quiz went. The lesson interview will join it here.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { extractError } from "@/shared/api/errors"
import { progressService, type QuizResult } from "../../api/progress-service"

const label = (score: number) =>
  score >= 80 ? "Ready" : score >= 60 ? "Nearly there" : score >= 40 ? "Needs more practice" : "Revise first"

const questions = (n: number) => `${n} ${n === 1 ? "question" : "questions"}`

function Outcome({ quiz }: { quiz: QuizResult }) {
  const text = "text-sm text-on-surface-variant"
  if (quiz.status === "no_quiz") return <p className={text}>This lesson has no quiz.</p>
  if (quiz.status === "not_started") return <p className={text}>Take the quiz to see your result here.</p>
  if (quiz.status === "not_recorded") {
    return (
      <>
        <p className="text-lg font-bold text-on-surface">Complete</p>
        <p className={text}>There is no quiz score. You finished this lesson before answers were saved.</p>
      </>
    )
  }
  if (quiz.score === null) {
    return (
      <>
        <p className="text-lg font-bold text-on-surface">{quiz.answered} of {quiz.total} answered</p>
        <p className={text}>Your score appears once every question has an answer.</p>
      </>
    )
  }
  return (
    <>
      <p className="flex items-baseline gap-3">
        <span className="text-5xl font-extrabold tabular-nums text-primary">{quiz.score}</span>
        <span className="text-lg font-bold text-on-surface">{label(quiz.score)}</span>
      </p>
      <dl className="mt-4 space-y-1.5 text-sm">
        <div className="flex justify-between gap-4">
          <dt className="text-on-surface">First try</dt>
          <dd className="tabular-nums font-semibold text-on-surface">{quiz.first_correct} of {quiz.total}</dd>
        </div>
        {quiz.latest_correct !== quiz.first_correct && (
          <div className="flex justify-between gap-4 text-on-surface-variant">
            <dt>After revising (not in the score)</dt>
            <dd className="tabular-nums">{quiz.latest_correct} of {quiz.total}</dd>
          </div>
        )}
      </dl>
      {quiz.new_questions > 0 && (
        <p className={`${text} mt-3`}>{questions(quiz.new_questions)} added since you finished. Your score stays as it was.</p>
      )}
    </>
  )
}

export function LessonResult({ lessonId }: { lessonId: string }) {
  const [quiz, setQuiz] = useState<QuizResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    progressService.lessonResult(lessonId)
      .then((r) => { if (alive) setQuiz(r) })
      .catch((e) => { if (alive) setError(extractError(e, "Couldn't load your result. Please reload the page.")) })
    return () => { alive = false }
  }, [lessonId])

  return (
    <section aria-labelledby="lesson-result" className="rounded-2xl border border-[#3a4a40]/25 bg-[#18221d] p-5 sm:p-6">
      <h2 id="lesson-result" className="mb-3 text-sm font-semibold text-on-surface-variant">Quiz result</h2>
      {error ? <p role="alert" className="text-sm text-amber-300">{error}</p>
        : quiz ? <Outcome quiz={quiz} />
        : <div className="h-14 w-40 animate-pulse rounded-lg bg-[#233029]" aria-label="Loading" />}
      <p className="mt-5 border-t border-[#3a4a40]/20 pt-4 text-xs text-on-surface-variant">
        A short interview for each lesson is on its way to this screen. The quiz alone completes the lesson.
      </p>
    </section>
  )
}
