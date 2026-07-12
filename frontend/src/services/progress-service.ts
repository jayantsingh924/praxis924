/*
 * Praxis924 — learner progress API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"

export interface LessonProgress {
  lesson_id: string
  completed: boolean
  challenge_passed: boolean
  completed_at?: string | null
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
}

export interface ReviewResult {
  lesson_id: string
  interval_index: number
  next_review_date: string
  last_reviewed_at?: string | null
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
  recordAttempt: (exerciseId: string, isCorrect: boolean, lessonId?: string, answer?: string): Promise<{ attemptId: string; isCorrect: boolean }> =>
    apiClient.post(`/progress/exercises/${exerciseId}/attempt`, {
      is_correct: isCorrect,
      answer: answer ?? null,
      lesson_id: lessonId ?? null,
    }).then((r) => ({ attemptId: r.data.attempt_id as string, isCorrect: r.data.is_correct as boolean })),
  getReviewQueue: (): Promise<ReviewItem[]> =>
    apiClient.get("/progress/review-queue").then((r) => r.data),
  markReviewed: (lessonId: string, remembered: boolean): Promise<ReviewResult> =>
    apiClient.post(`/progress/lessons/${lessonId}/review`, { remembered }).then((r) => r.data),
  getAchievements: (): Promise<Achievement[]> =>
    apiClient.get("/progress/achievements").then((r) => r.data),
}
