/*
 * Praxis924 — Lucy presence API client (Mentor OS, ADR 0020).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Read-only: the frontend PULLS Lucy's evolving presence for a surface. The learner is
 * resolved from the auth token server-side; never passed here.
 */
import { apiClient } from "@/shared/api/api-client"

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

import type { ReasonCode } from "@/domains/learning/api/practice-service"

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

/** LJX Phase A — Today's Mission (ADR 0025). ONE planner, many renderers: item 1 IS
 *  the Journey Authority's act verbatim, so this list and the Journey card can never
 *  disagree. Derived on read, day-pinned; ids are `m-<day>-<ordinal>`. */
export interface MissionItem {
  id: string
  kind: "continue" | "recommendation" | "review"
  title: string
  because: string          // seed — the renderer phrases it (reason_code for item 1)
  est_minutes: number
  skippable: boolean       // always true (D3)
  unlocks: string          // empty until curriculum metadata exists (LJX-R4)
  act: string              // item 1 only — the Authority's act
  lesson_id: string
  challenge_id: string
  challenge_lesson_id: string
  skill_id: string
  state: "pending" | "done" | "skipped"
}

export interface Mission {
  policy_version: string
  generated_at: string
  day: string
  warming_up: boolean
  headline_seed: string
  reason_seed: string
  budget_minutes: number   // internal cap — render the LABEL, never minutes (owner Q3)
  budget_label: "light" | "normal" | "focused" | "deep"
  evidence_goals: { done: number; total: number }
  items: MissionItem[]
  /** A5: present only when every item is done/skipped — composer-bound facts only. */
  reflection: { reviews_due_tomorrow: number } | null
}

export const mentorService = {
  mission: (): Promise<Mission> =>
    apiClient.get("/mentor/mission").then((r) => r.data),
  /** Decline one mission item for today — a signal, never an error (D3/P1). */
  skipMissionItem: (id: string): Promise<void> =>
    apiClient.post(`/mentor/mission/items/${id}/skip`).then(() => undefined),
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
