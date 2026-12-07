/*
 * Praxis924 — Learning State Model client (ADR 0021).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * PURE CLIENT of the frozen LSM contracts. The server owns learner state; surfaces render these
 * shapes verbatim and NEVER re-derive progression, resume, XP or unlock logic (Contract: a client
 * computing any of these is a defect).
 */
import { apiClient } from "@/shared/api/api-client"
import type { NextAction } from "./journey-service"

export interface HierarchyNode {
  slug: string
  name: string
}
export interface LessonRef extends HierarchyNode {
  id: string
}
export interface AncestryRef {
  technology: HierarchyNode | null
  domain: HierarchyNode | null
  framework: HierarchyNode | null
  path: HierarchyNode | null
  lesson: LessonRef
}
/** @deprecated LEGACY since 2026-08-02 (Journey Authority, A1). `next_action.reason_code`
 *  is the single reason vocabulary; this key stays only because the ADR 0021 payload is
 *  frozen additive-only. No new surface may read it. */
export type ResumeReason = "continue_lesson" | "next_in_path" | "next_path" | "review_due" | "track_start" | "all_caught_up"
export interface ResumeState {
  last_opened: AncestryRef | null
  last_completed: AncestryRef | null
  current_lesson: AncestryRef | null
  last_activity: string | null
  /** @deprecated see ResumeReason — read `next_action` instead. */
  resume_reason: ResumeReason
  /** The Journey Authority's GLOBAL act: the one thing to do next, anywhere. */
  next_action: NextAction
}
export interface ProgressScope {
  scope: "path" | "framework" | "technology" | "platform"
  slug: string | null
  name: string
  completed: number
  total: number
  pct: number
}
export interface XpState {
  xp: number
  level: number
  title: string
  next_level_at: number
  in_level: number
  level_pct: number
  formula_version: number
}
export interface LearnerState {
  version: number
  track: { technology: string | null; position: AncestryRef | null }
  resume: ResumeState
  progress: ProgressScope[]
  xp: XpState
  streak: { days: number; active_days: number }
  accuracy_pct: number
  /** Ordered paths in the learner's current leaf. `identity`/`identity_future` are
   *  owner-authored curriculum assets (ADR 0031 Am.1) — empty string renders as
   *  silence, never invented copy. `done`/`total` count published lessons. */
  unlocks: { path: string; name: string; unlocked: boolean; completed: boolean;
             done: number; total: number; identity: string; identity_future: string }[]
  /** The WHOLE track's paths, canonical order — the Journey page's spine (ADR 0031
   *  Am.1). Distinct from `unlocks`, which answers a single leaf's gating question. */
  journey: { path: string; name: string; done: number; total: number; completed: boolean;
             identity: string; identity_future: string }[]
  /** WHICH journey `journey` is. "goal" = the active goal's path (the authority);
   *  "legacy" = a pre-goal learner's track journey; "none" = no current journey.
   *  An empty `journey` alone cannot say this — a brand-new track is empty too. */
  current_journey?: { kind: "goal" | "legacy" | "none"; goal_id: string | null; title: string | null }
  recommendations: Record<string, unknown>[]
  generated_at: string
}


/** ADR 0030 — the 7-day PROJECTION (never a plan, never stored). Items carry semantic
 *  reason_codes; Lucy translates them (JS-4/JS-7). Past dates never appear (JS-1). */
export interface PlanItem {
  kind: "review" | "lesson" | "checkpoint"
  title: string
  est_minutes: number
  reason_codes: string[]
  lesson_id: string
  task_id: string
}
export interface PlanDay {
  date: string
  is_today: boolean
  items: PlanItem[]
}
export interface LearnerPlan {
  policy_version: string
  generated_at: string
  horizon_days: number
  confidence: "warming_up" | "confident"
  study_weekdays: number[]
  days: PlanDay[]
  /** Observed pace. Only meaningful when `confidence === "confident"` — the Journey
   *  stays silent about time otherwise rather than inventing an estimate (JS-9). */
  pace?: { lessons_per_active_week: number; typical_lesson_minutes: number }
}

export const learnerService = {
  getState: (): Promise<LearnerState> => apiClient.get("/learner/state").then((r) => r.data),
  getResume: (): Promise<ResumeState> => apiClient.get("/learner/resume").then((r) => r.data),
  /** ADR 0030 S2: the next 7 days, derived on read. */
  getPlan: (): Promise<LearnerPlan> => apiClient.get("/learner/schedule").then((r) => r.data),
}
