/*
 * Praxis924 — learner progress API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"
import type { NextAction } from "./journey-service"

export interface LessonProgress {
  lesson_id: string
  completed: boolean
  challenge_passed: boolean
  completed_at?: string | null
}

/* ── Completion State Machine (contract 2026-07-31, RATIFIED) ──
 * The canonical per-lesson learner state — derived server-side on every read,
 * never stored, never re-derived client-side. Surfaces render `state`; the old
 * `if completed / if attempts` component logic is DELETED, not fallback'd
 * (owner ruling, Amendment 2). */
export type LessonStateName = "unread" | "reading" | "quiz_done" | "reviewed" | "practiced" | "mastered"

export const LESSON_STATE_RANK: Record<LessonStateName, number> = {
  unread: 0, reading: 1, quiz_done: 2, reviewed: 3, practiced: 4, mastered: 5,
}

/** rank(state) ≥ rank(atLeast) — the ONLY comparison surfaces may do. */
export function stateAtLeast(state: LessonStateName | undefined, atLeast: LessonStateName): boolean {
  return !!state && LESSON_STATE_RANK[state] >= LESSON_STATE_RANK[atLeast]
}

/** Step 2 (contract D5) — what the learner answered last time.
 *  `stale` = the exercise was regenerated since; the answer belongs to a question
 *  they can no longer see, so it must never be painted onto today's content. */
export interface PriorAttempt {
  exercise_id: string
  attempt_id: string
  is_correct: boolean
  answer: string | null
  created_at: string
  attempts: number
  stale: boolean
}

export interface LessonState {
  lesson_id: string
  state: LessonStateName
  /** Engine confidence, present only at mastered: "provisional" | "high".
   *  NOT the act's certainty — see `next_action.certainty`, which is a different
   *  concept and deliberately a different word. */
  confidence: string
  /** The Journey Authority's SCOPED act (contract 2026-08-02): what to do next from
   *  this lesson. Absent on the bulk framework read, which paints checkmarks and has
   *  no use for it. */
  next_action?: NextAction
  /** The strongest evidence marker — never a mastery gate (OQ-3). */
  challenge_proven: boolean
  facts: {
    reading_finished: boolean
    /** R9 — checkpoint membership, decided by lesson_state_service and RENDERED here.
     *  No surface re-derives which exercises form the checkpoint (rule A1); before this,
     *  the lesson viewer and the practice list each computed "first two MCQs" separately. */
    checkpoint_ids?: string[]
    checkpoint_total?: number
    /** ATTEMPTED, never passed (R9). */
    checkpoint_attempted?: boolean
    gradeable_total: number
    gradeable_attempted: number
    wrong_answers: number
    reviewed_at: string | null
    skill_count: number
  }
}

export interface ProgressSummary {
  lessons_completed: number
  lessons_total: number
  completion_pct: number
  exercises_attempted: number
  exercises_correct: number
  accuracy_pct: number
  active_days: number
  streak_days: number
}

export interface Achievement {
  key: string
  label: string
  description: string
  icon: string
  unlocked: boolean
  unlocked_at?: string | null
}

export interface ReviewItem {
  lesson_id: string
  lesson_title: string
  lesson_slug: string
  next_review_date: string
  interval_index: number
  last_reviewed_at?: string | null
  /** Audit G1: the lesson's home technology — the queue is deliberately cross-track,
   *  and consumers label items from outside the active track. */
  technology_slug?: string
  technology_name?: string
}

export interface ReviewResult {
  lesson_id: string
  interval_index: number
  next_review_date: string
  last_reviewed_at?: string | null
}


/** LJX Phase D — the learner's rhythm for one month. An EVIDENCE VIEWER payload:
 *  three canonical markers, recorded facts only, no acts/CTAs (owner rule). */
export interface CalendarDay {
  date: string
  completed: number
  completed_titles: string[]
  reviews_due: number
  review_titles: string[]
  milestones: number
}
export interface LearningCalendar {
  month: string          // YYYY-MM
  days: CalendarDay[]    // days with nothing recorded are ABSENT
}

/** An answer as the learner gave it. The server marks it. */
export interface AnswerSubmission {
  exerciseId: string
  lessonId: string | null
  answer: string | null
  /** Position in the question's stored options, so a translated option is still marked right. */
  optionIndex?: number | null
  /** The `content_version` the question was shown with. */
  contentVersion?: string | null
  /** Answered in the quick recall, which is no part of the quiz. */
  recall?: boolean
}

/** A lesson's score. `score` is null until every question has a first answer. */
export interface QuizResult {
  status: "no_quiz" | "not_started" | "in_progress" | "complete" | "not_recorded"
  total: number
  answered: number
  first_correct: number
  latest_correct: number
  score: number | null
  new_questions: number
}

export const progressService = {
  summary: (): Promise<ProgressSummary> =>
    apiClient.get("/progress/summary").then((r) => r.data),
  completedLessonIds: (): Promise<string[]> =>
    apiClient.get("/progress/lessons/completed").then((r) => r.data),
  getLesson: (lessonId: string): Promise<LessonProgress> =>
    apiClient.get(`/progress/lessons/${lessonId}`).then((r) => r.data),
  setComplete: (lessonId: string, completed: boolean): Promise<LessonProgress> =>
    apiClient.post(`/progress/lessons/${lessonId}/complete`, { completed }).then((r) => r.data),
  markChallengePassed: (lessonId: string): Promise<LessonProgress> =>
    apiClient.post(`/progress/lessons/${lessonId}/challenge-passed`).then((r) => r.data),
  recordAttempt: (a: AnswerSubmission): Promise<{ attemptId: string; isCorrect: boolean }> =>
    apiClient.post(`/progress/exercises/${a.exerciseId}/attempt`, {
      answer: a.answer,
      option_index: a.optionIndex ?? null,
      content_version: a.contentVersion ?? null,
      lesson_id: a.lessonId,
      recall: a.recall ?? false,
    }).then((r) => ({ attemptId: r.data.attempt_id as string, isCorrect: r.data.is_correct as boolean })),
  getReviewQueue: (): Promise<ReviewItem[]> =>
    apiClient.get("/progress/review-queue").then((r) => r.data),
  markReviewed: (lessonId: string, remembered: boolean): Promise<ReviewResult> =>
    apiClient.post(`/progress/lessons/${lessonId}/review`, { remembered }).then((r) => r.data),
  getAchievements: (): Promise<Achievement[]> =>
    apiClient.get("/progress/achievements").then((r) => r.data),

  /* ── Completion State Machine ── */
  lessonState: (lessonId: string): Promise<LessonState> =>
    apiClient.get(`/progress/lessons/${lessonId}/state`).then((r) => r.data),
  /** First-open act (unread → reading). Idempotent. */
  openLesson: (lessonId: string): Promise<LessonState> =>
    apiClient.post(`/progress/lessons/${lessonId}/open`).then((r) => r.data),
  /** The explicit "I finished this lesson" act (contract D4). Idempotent. */
  finishReading: (lessonId: string): Promise<LessonState> =>
    apiClient.post(`/progress/lessons/${lessonId}/finish-reading`).then((r) => r.data),
  /** The wrong-answer review act (Amendment 1/OQ-1 — NOT spaced repetition). */
  quizReviewComplete: (lessonId: string): Promise<LessonState> =>
    apiClient.post(`/progress/lessons/${lessonId}/quiz-review-complete`).then((r) => r.data),
  /** BULK states for a framework's published lessons — ONE call for the chapter
   * rail / course views (owner ruling: never N per-lesson GETs). */
  frameworkLessonStates: (frameworkId: string): Promise<LessonState[]> =>
    apiClient.get(`/progress/frameworks/${frameworkId}/lesson-states`).then((r) => r.data),
  /** Step 2 — the learner's own latest attempt per exercise in a lesson, so a
   * revisited quiz shows what they answered instead of a blank slate. */
  lessonAttempts: (lessonId: string): Promise<{ lesson_id: string; attempts: PriorAttempt[]; recall: PriorAttempt[] }> =>
    apiClient.get(`/progress/lessons/${lessonId}/attempts`).then((r) => r.data),
  /** The lesson's score: first try, and after revising. */
  lessonResult: (lessonId: string): Promise<QuizResult> =>
    apiClient.get(`/progress/lessons/${lessonId}/result`).then((r) => r.data.quiz),
  /** Phase D: one month of rhythm facts (● completed · ▲ review due · ★ milestone). */
  calendar: (month?: string): Promise<LearningCalendar> =>
    apiClient.get("/progress/calendar", { params: month ? { month } : {} }).then((r) => r.data),
}
