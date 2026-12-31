/*
 * Praxis924 — one learner's progress in one lesson: the server's state plus their latest answers.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Read once for all five screens, so they cannot disagree with each other.
 */
import { useCallback, useEffect, useRef, useState } from "react"
import { progressService, stateAtLeast, type LessonState, type PriorAttempt } from "../api/progress-service"

export interface LessonProgressData {
  state: LessonState | null
  /** Quiz answers. */
  priors: Record<string, PriorAttempt>
  /** Quick recall answers, never shown in the quiz. */
  recalls: Record<string, PriorAttempt>
  /** Both reads have finished. The quiz waits for it, because its question list depends on both. */
  ready: boolean
  setState: (s: LessonState) => void
  /** Re-read both after an answer is saved. `quizCompleted` is true only for the answer that did it. */
  refresh: () => Promise<{ quizCompleted: boolean }>
}

const byExercise = (attempts: PriorAttempt[]) =>
  Object.fromEntries(attempts.map((a) => [a.exercise_id, a]))

export function useLessonProgress(lessonId: string, enabled: boolean): LessonProgressData {
  const [state, setStateValue] = useState<LessonState | null>(null)
  const [priors, setPriors] = useState<Record<string, PriorAttempt>>({})
  const [recalls, setRecalls] = useState<Record<string, PriorAttempt>>({})
  const [ready, setReady] = useState(false)
  // Read inside promise callbacks, which would otherwise see the state from when they started.
  const stateRef = useRef<LessonState | null>(null)

  const setState = useCallback((s: LessonState) => {
    stateRef.current = s
    setStateValue(s)
  }, [])

  const setAnswers = useCallback((r: { attempts: PriorAttempt[]; recall: PriorAttempt[] }) => {
    setPriors(byExercise(r.attempts))
    setRecalls(byExercise(r.recall))
  }, [])

  useEffect(() => {
    if (!enabled) return
    let alive = true
    // Opening is the first act (unread -> reading) and returns the state, so it is also the read.
    // Either call may fail: the lesson still reads fine, without its progress.
    const opened = progressService.openLesson(lessonId).then((s) => { if (alive) setState(s) })
    const answered = progressService.lessonAttempts(lessonId).then((r) => { if (alive) setAnswers(r) })
    Promise.allSettled([opened, answered]).then(() => { if (alive) setReady(true) })
    return () => { alive = false }
  }, [enabled, lessonId, setState, setAnswers])

  const refresh = useCallback(async () => {
    const [s, a] = await Promise.all([progressService.lessonState(lessonId), progressService.lessonAttempts(lessonId)])
    const quizCompleted =
      !stateAtLeast(stateRef.current?.state, "quiz_done") && stateAtLeast(s.state, "quiz_done")
    setAnswers(a)
    setState(s)
    return { quizCompleted }
  }, [lessonId, setState, setAnswers])

  return { state, priors, recalls, ready, setState, refresh }
}
