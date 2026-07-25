/*
 * Praxis924 — Learning State Model client (ADR 0021).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * PURE CLIENT of the frozen LSM contracts. The server owns learner state; surfaces render these
 * shapes verbatim and NEVER re-derive progression, resume, XP or unlock logic (Contract: a client
 * computing any of these is a defect).
 */
import { apiClient } from "./api-client"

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
export type ResumeReason = "continue_lesson" | "next_in_path" | "next_path" | "review_due" | "track_start" | "all_caught_up"
export interface ResumeState {
  last_opened: AncestryRef | null
  last_completed: AncestryRef | null
  current_lesson: AncestryRef | null
  last_activity: string | null
  resume_reason: ResumeReason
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
  unlocks: { path: string; name: string; unlocked: boolean; completed: boolean }[]
  recommendations: Record<string, unknown>[]
  generated_at: string
}

export const learnerService = {
  getState: (): Promise<LearnerState> => apiClient.get("/learner/state").then((r) => r.data),
  getResume: (): Promise<ResumeState> => apiClient.get("/learner/resume").then((r) => r.data),
}
