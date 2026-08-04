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
  challenge_id: string
  challenge_title: string
  challenge_lesson_id: string
  progressed: boolean
}

export interface TimelineEntry {
  kind: "lesson_completed" | "mastery_milestone" | "challenge_solved" | "readiness_updated"
  occurred_at: string
  title_seed: string
  skill_id: string
  lesson_id: string
  /** Audit S5: the entry's home technology — the client labels history from another
   *  track instead of letting it read as current guidance. Empty when unanchored. */
  technology_slug: string
  technology_name: string
}

export interface MentorTimeline {
  policy_version: string
  generated_at: string
  entries: TimelineEntry[]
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
  /** Completion State Machine — canonical derived state (contract 2026-07-31). */
  lesson_state: string
  lesson_state_confidence: string
  challenge_proven: boolean
  skills: LessonContextSkill[]
  challenge: { challenge_id: string; title: string } | null
}

export interface NarrativeAdvanced {
  skill_id: string
  name: string
  correct_attempts: number
}

export interface NarrativeNeeds {
  skill_id: string
  name: string
  state: string
  reason_codes: ReasonCode[]
}

export interface MentorHome {
  policy_version: string
  generated_at: string
  narrative: { advanced: NarrativeAdvanced[]; needs_evidence: NarrativeNeeds[] }
  readiness: { technology: string; value: number; skill_count: number } | null
  digest: {
    attempts: number
    correct: number
    challenges_passed: number
    skills_practiced: number
    active_days: number
  } | null
}

/* ── Observation + Recommendation Engine (ADR 0024, Slice 2 consumption) ── */

/** An active observation — the engine's persisted, inspectable claim (D3/D5). */
export interface MentorObservation {
  id: string
  kind: string
  skill_id: string
  skill_name: string
  /** Server-authored canonical claim — shown under "based on what?", never re-generated. */
  statement_seed: string
  confidence: string // medium | high (low unreachable in v1)
  evidence_count: number
  generated_at: string
}

/** D8: the full chain under a recommendation, down to attempt ids. */
export interface MentorBecause {
  observation_id: string
  statement_seed: string
  evidence_refs: string[]
}

export interface MentorRecommendation {
  action: string
  label: string
  skill_id: string
  skill_name: string
  est_minutes: number
  because: MentorBecause[]
}

export interface MentorObservations {
  policy_version: string
  generated_at: string
  observations: MentorObservation[]
}

export interface MentorRecommendations {
  policy_version: string
  generated_at: string
  recommendations: MentorRecommendation[]
}

export const mentorService = {
  presence: (surface: "dashboard" | "learn" | "progress" | "practice" = "dashboard"): Promise<MentorPresence> =>
    apiClient.get("/mentor/presence", { params: { surface } }).then((r) => r.data),
  timeline: (): Promise<MentorTimeline> =>
    apiClient.get("/mentor/timeline").then((r) => r.data),
  lessonContext: (lessonId: string): Promise<LessonContext> =>
    apiClient.get(`/mentor/lesson-context/${lessonId}`).then((r) => r.data),
  home: (): Promise<MentorHome> => apiClient.get("/mentor/home").then((r) => r.data),
  observations: (): Promise<MentorObservations> =>
    apiClient.get("/mentor/observations").then((r) => r.data),
  recommendations: (): Promise<MentorRecommendations> =>
    apiClient.get("/mentor/recommendations").then((r) => r.data),
  /** Learner refusal (C4): the observation never resurfaces, and drops out of every chain. */
  dismissObservation: (id: string): Promise<void> =>
    apiClient.post(`/mentor/observations/${id}/dismiss`).then(() => undefined),
}
