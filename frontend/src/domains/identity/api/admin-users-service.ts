/*
 * Praxis924 — admin user-management API client.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { apiClient } from "@/shared/api/api-client"
import { CurrentLesson } from "@/domains/administration/api/admin-analytics-service"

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
  // Present on AdminUserOut/UserBase server-side but was never threaded
  // through here — this is why neither the admin dashboard nor the PDF
  // report ever rendered a learner's real photo (learner-report-card-v2).
  avatar_url?: string | null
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
  // Real-time presence (same signal as the "Online only" list filter) — unlike
  // `active`, which is an account-enabled flag that equals `total` for any
  // install that has never deactivated anyone.
  online_now: number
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

/**
 * The canonical learner report (`learner-report-card-v2`) — the ONE
 * server-computed answer to "is this learner at risk, and when were they
 * last active", read by both the admin dashboard and the PDF export. Four
 * concepts that used to collide under overlapping "active" language get
 * their own field here on purpose:
 *  - `account`    — the is_active enable/disable flag (rarely changes)
 *  - `presence`   — is the learner online RIGHT NOW
 *  - `engagement` — the risk grade/score (completion/accuracy/recency/streak)
 *  - `recent_activity` — split into LEARNING events vs ACCOUNT events; never
 *    merge a login into a "last active" figure that also claims to describe
 *    learning progress, or a login-only learner reads as self-contradictory
 *    (this is the exact bug this type exists to make impossible again).
 */
export interface LearnerReportPerson {
  id: string
  full_name: string
  email: string
  role: UserRole
  avatar_url: string | null
  joined_at: string
}

export interface LearnerReportAccount {
  status: "active" | "deactivated"
}

export interface LearnerReportPresence {
  is_online: boolean
}

export interface LearnerReportEngagement {
  grade: "NEW" | "S" | "A" | "B" | "C" | "D"
  // null for grades NEW/S — not enough history to score yet; never a
  // fabricated 0, which would read as a real (bad) score.
  score: number | null
  headline: string
  verdict: string
}

export interface LearnerReportProgress {
  lessons_completed: number
  lessons_total: number
  completion_pct: number
  lessons_remaining: number
  // Factual — "has this learner ever completed a lesson or attempted an
  // exercise?" — set backend-side so the PDF/dashboard never have to invent
  // this distinction (and never disagree about it). See
  // learner_report_service._learning_status.
  status: "not_started" | "in_progress"
}

export interface LearnerReportPractice {
  exercises_attempted: number
  exercises_correct: number
  accuracy_pct: number
}

export interface LearnerReportConsistency {
  streak_days: number
  active_days: number
}

export interface LearnerReportSessions {
  login_count: number
  // null (not 0) when login_count === 0 — "not tracked" vs. a real zero.
  total_time_seconds: number | null
  avg_session_seconds: number | null
  last_login_at: string | null
}

export interface LearnerReportEvent {
  type: string
  label: string
  at: string
}

export interface LearnerReportRecentActivity {
  learning: LearnerReportEvent[]
  account: LearnerReportEvent[]
}

export interface LearnerReportTopLesson {
  lesson_id: string
  title: string
  total_seconds: number
  last_viewed_at: string
}

export interface LearnerReportRecommendation {
  action: "encourage_start" | "re_engage" | "none"
  reason: string | null
}

export interface LearnerReport {
  learner: LearnerReportPerson
  account: LearnerReportAccount
  presence: LearnerReportPresence
  engagement: LearnerReportEngagement
  learning_progress: LearnerReportProgress
  practice: LearnerReportPractice
  consistency: LearnerReportConsistency
  sessions: LearnerReportSessions
  recent_activity: LearnerReportRecentActivity
  top_lessons: LearnerReportTopLesson[]
  recommendation: LearnerReportRecommendation
  // admin-active-learners-drilldown: the SAME shared signal the active-learners
  // list uses (analytics_metrics_service.current_lesson_for_users) — never a
  // second, independently-computed "what are they working on" for this page.
  current_lesson: CurrentLesson | null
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
  report: (id: string): Promise<LearnerReport> =>
    apiClient.get(`/admin/users/${id}/report`).then((r) => r.data),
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
