/*
 * Praxis924 — admin user-management API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { apiClient } from "./api-client"

export type UserRole = "user" | "admin"
export type ExperienceLevel = "fresher" | "1-3_years" | "3-5_years" | "senior"

export interface ManagedUser {
  id: string
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  experience_level: ExperienceLevel
  target_role: string
  target_companies: string
  created_at: string
  updated_at?: string | null
  is_online?: boolean | null
}

export interface UserListResponse {
  items: ManagedUser[]
  total: number
}

export interface UserStats {
  total: number
  admins: number
  learners: number
  active: number
  inactive: number
}

export interface UserListParams {
  q?: string
  role?: UserRole
  is_active?: boolean
  is_online?: boolean
  skip?: number
  limit?: number
}

export interface CreateUserPayload {
  email: string
  password: string
  full_name: string
  role?: UserRole
  target_role?: string
}

export interface UpdateUserPayload {
  full_name?: string
  role?: UserRole
  is_active?: boolean
  target_role?: string
  password?: string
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

export interface RecentCompletion {
  lesson_id: string
  title: string
  completed_at: string | null
  challenge_passed: boolean
}

export interface UserProgress {
  summary: ProgressSummary
  recent_completions: RecentCompletion[]
  last_active: string | null
}

export interface LoginSession {
  id: string
  login_at: string
  last_seen_at: string
  ended_at: string | null
  duration_seconds: number
  ip_address: string | null
  user_agent: string | null
  is_online: boolean
}

export interface LessonTimeEntry {
  lesson_id: string
  title: string
  total_seconds: number
  last_heartbeat_at: string
}

export interface ActivityEvent {
  type: "login" | "logout" | "lesson_completed" | "exercise_attempt"
  at: string
  label: string
  meta?: { ip?: string | null } | null
}

export interface ActivityTotals {
  session_count: number
  total_login_seconds: number
  avg_session_seconds: number
  last_login_at: string | null
  total_lesson_seconds: number
}

export interface UserActivity {
  sessions: LoginSession[]
  lesson_time: LessonTimeEntry[]
  timeline: ActivityEvent[]
  totals: ActivityTotals
}

/**
 * One graded exercise attempt, with the question the learner ACTUALLY saw.
 *
 * Three fields are nullable for structural reasons, not as edge cases — the UI has
 * to render all three states:
 *  • `exercise_id` / `lesson_id` / `lesson_title` — an attempt outlives the content
 *    it was answered against (ADR 0010), so a fully orphaned attempt is normal.
 *  • `snapshot_available: false` — no immutable snapshot exists (permanent for
 *    attempts recorded before snapshots shipped). `question` is then a placeholder
 *    and `correct_answer` / `solution` are null. Never show today's exercise text
 *    in its place: that is a different question the learner never read.
 */
export interface AttemptRecord {
  attempt_id: string
  lesson_id: string | null
  lesson_title: string | null
  exercise_id: string | null
  is_correct: boolean
  /** What the learner answered. */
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

export interface AttemptListResponse {
  attempts: AttemptRecord[]
  total: number
}

export interface AttemptParams {
  lesson_id?: string
  limit?: number
  offset?: number
}

export const adminUsersService = {
  list: (params: UserListParams = {}): Promise<UserListResponse> =>
    apiClient.get("/admin/users", { params }).then((r) => r.data),
  stats: (): Promise<UserStats> =>
    apiClient.get("/admin/users/stats").then((r) => r.data),
  get: (id: string): Promise<ManagedUser> =>
    apiClient.get(`/admin/users/${id}`).then((r) => r.data),
  progress: (id: string): Promise<UserProgress> =>
    apiClient.get(`/admin/users/${id}/progress`).then((r) => r.data),
  activity: (id: string): Promise<UserActivity> =>
    apiClient.get(`/admin/users/${id}/activity`).then((r) => r.data),
  attempts: (id: string, params: AttemptParams = {}): Promise<AttemptListResponse> =>
    apiClient.get(`/admin/users/${id}/attempts`, { params }).then((r) => r.data),
  create: (payload: CreateUserPayload): Promise<ManagedUser> =>
    apiClient.post("/admin/users", payload).then((r) => r.data),
  update: (id: string, payload: UpdateUserPayload): Promise<ManagedUser> =>
    apiClient.patch(`/admin/users/${id}`, payload).then((r) => r.data),
  remove: (id: string): Promise<void> =>
    apiClient.delete(`/admin/users/${id}`).then(() => undefined),
  sendReengagementEmail: (id: string): Promise<{ message: string }> =>
    apiClient.post(`/admin/users/${id}/send-reengagement-email`).then((r) => r.data),
}
