/*
 * Praxis924 — admin platform-analytics API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"

export interface DayCount {
  date: string
  count: number
}

export interface TopLesson {
  lesson_id: string
  title: string
  completions: number
}

export interface RecentSignup {
  id: string
  full_name: string
  email: string
  role: string
  created_at: string
}

export interface AnalyticsOverview {
  users: {
    total: number
    active: number
    admins: number
    learners: number
    new_7d: number
  }
  content: {
    technologies: number
    frameworks: number
    lessons: number
    published: number
    generated: number
  }
  engagement: {
    completions: number
    completions_7d: number
    attempts: number
    accuracy_pct: number
    active_learners_7d: number
  }
  signups_by_day: DayCount[]
  /** Exercise attempts per day. */
  activity_by_day: DayCount[]
  /** Logins per day — the densest engagement signal the platform records. */
  logins_by_day: DayCount[]
  top_lessons: TopLesson[]
  recent_users: RecentSignup[]
}

/**
 * admin-active-learners-drilldown — the KPI → list workflow for "Active
 * learners". `CurrentLesson` mirrors the backend's shared
 * `analytics_metrics_service.current_lesson_for_users` shape exactly (also
 * used by `LearnerReport.current_lesson` in admin-users-service.ts) — the
 * SAME field names on both, never redefined per consumer.
 */
export interface CurrentLesson {
  lesson_id: string
  title: string
  technology: string
  // admin-learning-kpi-drilldowns: the domain/framework ("path") — resolved by
  // the SAME query as `technology`, so every consumer gains this for free.
  domain: string
  framework: string
}

export interface ActiveLearnerRow {
  user_id: string
  full_name: string
  email: string
  avatar_url: string | null
  completion_pct: number
  accuracy_pct: number
  last_learning_activity: string | null
  current_lesson: CurrentLesson | null
}

export interface ActiveLearnersResponse {
  items: ActiveLearnerRow[]
  total: number
}

export interface ActiveLearnersParams {
  days?: number
  limit?: number
  offset?: number
}

/**
 * admin-learning-kpi-drilldowns — platform-wide (across ALL learners)
 * individual-event feeds backing the "Completions" and "Exercise accuracy"
 * KPI drill-downs. Distinct from `ActiveLearnerRow` (a per-learner summary)
 * and `TopLesson` (a grouped count) — these are raw, individual events.
 */
export interface RecentCompletionRow {
  user_id: string
  full_name: string
  email: string
  lesson_id: string
  lesson_title: string
  completed_at: string
}

export interface RecentCompletionsResponse {
  items: RecentCompletionRow[]
  total: number
}

/** Mirrors `AttemptRecord` (admin-users-service.ts) plus learner attribution —
 * same shape as the per-learner attempt, so `AttemptCard` can render both. */
export interface RecentAttemptRow {
  attempt_id: string
  learner_id: string
  learner_name: string
  learner_email: string
  lesson_id: string | null
  lesson_title: string | null
  exercise_id: string | null
  is_correct: boolean
  answer: string | null
  duration_ms: number | null
  hint_count: number | null
  created_at: string
  snapshot_available: boolean
  question: string
  options: string | null
  correct_answer: string | null
  solution: string | null
  objective: string | null
}

export interface RecentAttemptsResponse {
  items: RecentAttemptRow[]
  total: number
}

export interface RecentListParams {
  limit?: number
  offset?: number
}

/**
 * admin-analytics-recharts (P1.1) — the four range-controlled headline trend
 * series, kept separate from `AnalyticsOverview` so the range selector
 * refetches only these, not the whole dashboard's headline computation.
 */
export interface TrendsResponse {
  days: number
  active_learners_by_day: DayCount[]
  completions_by_day: DayCount[]
  attempts_by_day: DayCount[]
  signups_by_day: DayCount[]
}

export interface TrendsParams {
  days?: 7 | 30 | 90
}

export const adminAnalyticsService = {
  overview: (): Promise<AnalyticsOverview> =>
    apiClient.get("/admin/analytics/overview").then((r) => r.data),
  activeLearners: (params: ActiveLearnersParams = {}): Promise<ActiveLearnersResponse> =>
    apiClient.get("/admin/analytics/active-learners", { params }).then((r) => r.data),
  recentCompletions: (params: RecentListParams = {}): Promise<RecentCompletionsResponse> =>
    apiClient.get("/admin/analytics/recent-completions", { params }).then((r) => r.data),
  recentAttempts: (params: RecentListParams = {}): Promise<RecentAttemptsResponse> =>
    apiClient.get("/admin/analytics/recent-attempts", { params }).then((r) => r.data),
  trends: (params: TrendsParams = {}): Promise<TrendsResponse> =>
    apiClient.get("/admin/analytics/trends", { params }).then((r) => r.data),
}
