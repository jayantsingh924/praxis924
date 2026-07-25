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

export const mentorService = {
  presence: (surface: "dashboard" | "learn" | "progress" = "dashboard"): Promise<MentorPresence> =>
    apiClient.get("/mentor/presence", { params: { surface } }).then((r) => r.data),
}
