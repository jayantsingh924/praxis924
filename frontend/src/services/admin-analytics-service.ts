/*
 * Praxis924 — admin platform-analytics API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"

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

export const adminAnalyticsService = {
  overview: (): Promise<AnalyticsOverview> =>
    apiClient.get("/admin/analytics/overview").then((r) => r.data),
}
