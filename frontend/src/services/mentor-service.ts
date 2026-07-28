/*
 * Praxis924 — Lucy presence API client (Mentor OS, ADR 0020).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Read-only: the frontend PULLS Lucy's evolving presence for a surface. The learner is
 * resolved from the auth token server-side; never passed here.
 */
import { apiClient } from "./api-client"

export interface PresenceItem {
  skill_id: string
  skill_name: string
  kind: string
  reason: string
  est_minutes: number
  lesson_id: string
  lesson_title: string
}

export interface ContinuityNote {
  kind: string
  text_seed: string
}

export interface MentorPresence {
  surface: string
  lead: string            // the one facet Lucy surfaces now: warming_up | celebration | focus | ...
  warming_up: boolean
  greeting_seed: string
  today_focus: PresenceItem[]
  est_minutes: number
  encouragement: string
  continuity: ContinuityNote[]
}

import type { ReasonCode } from "./practice-service"

export interface LessonContextSkill {
  skill_id: string
  slug: string
  name: string
  state: "unknown" | "weak" | "developing" | "strong"
  rung: "silent" | "soft" | "firm" | "mastery"
  provisional: boolean
  attempts: number
  reason_codes: ReasonCode[]
}

export interface LessonContext {
  policy_version: string
  generated_at: string
  lesson_id: string
  skills: LessonContextSkill[]
  challenge: { challenge_id: string; title: string } | null
}

export const mentorService = {
  presence: (surface: "dashboard" | "learn" | "progress" = "dashboard"): Promise<MentorPresence> =>
    apiClient.get("/mentor/presence", { params: { surface } }).then((r) => r.data),
  lessonContext: (lessonId: string): Promise<LessonContext> =>
    apiClient.get(`/mentor/lesson-context/${lessonId}`).then((r) => r.data),
}
