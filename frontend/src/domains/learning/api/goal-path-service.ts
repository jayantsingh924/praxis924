/*
 * Praxis924 — Goal-to-Path API client (Goal Engine P0).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Read-mostly: the backend owns every decision here. The client never computes a gap, never
 * decides what to skip, and never re-sorts the path — the whole point of the engine is that
 * the sequence is deterministic server-side (Mentor OS decides; the UI renders).
 */
import { apiClient } from "@/shared/api/api-client"

/** "mapped" = resolved to a canonical SkillNode; "unmapped" = Praxis has no such skill yet.
 *  An unmapped requirement is shown to the learner, never silently dropped. */
export interface GoalRequirement {
  label: string
  priority: string
  source_terms: string[]
  mapped_skill_id: string | null
  mapped_skill_slug: string | null
  mapped_skill_name: string | null
  mapping_status: string
}

/** One required skill compared against the learner's evidence.
 *  status: "already_strong" | "needs_validation" | "needs_learning" | "needs_assessment". */
export interface GoalSkillGap {
  skill_id: string
  skill_slug: string
  skill_name: string
  requirement_label: string
  priority: string
  status: string
  effective_mastery: number
  certainty: number
  attempts: number
  reason: string
}

/** action: "learn" | "validate" | "content_gap" (in `path`) or "skip" (in `skipped`). */
export interface GoalPathItem {
  id: string
  action: string
  title: string
  skill_id: string | null
  skill_slug: string | null
  skill_name: string | null
  lesson_id: string | null
  lesson_title: string | null
  /** `validate` only: the lesson whose quiz can confirm the skill. */
  practice_lesson_id?: string | null
  /** `skip` only: the lessons this proven skill took off the plan. */
  removed_lessons?: { id: string; title: string }[]
  reason: string
  status: string
  week_number?: number | null
}

export interface GoalPathSummary {
  catalog_skills: number
  required_skills: number
  /** Required skills Praxis has published, tagged content for.
   *  `required_skills - covered_skills === content_gaps` always holds. */
  covered_skills: number
  already_strong: number
  needs_validation: number
  needs_learning: number
  /** Skills Praxis has NO evidence for. Distinct from needs_learning on purpose: absence of
   *  data is not a claim that the learner lacks the skill. */
  needs_assessment: number
  content_gaps: number
  /** Lessons NOT scheduled because evidence already supports their skill — the product's
   *  headline number ("we removed N lessons you don't need"). */
  removed_lessons: number
  action_count: number
}

export interface GoalSchedule {
  target_date: string
  total_weeks: number
  weeks_remaining: number
  weekly_capacity: number
  total_actions: number
  completed_actions: number
  remaining_actions: number
  estimated_weeks_remaining: number
  projected_finish_date: string
  state: "complete" | "blocked_by_content" | "on_track" | "at_risk"
}

export interface GoalPath {
  goal_id: string
  title: string
  /** Why the learner is here, carried from onboarding: interview_prep | skill_enhancement |
   *  job_switch | certification. */
  goal_type: string | null
  schedule: GoalSchedule | null
  summary: GoalPathSummary
  requirements: GoalRequirement[]
  gaps: GoalSkillGap[]
  path: GoalPathItem[]
  skipped: GoalPathItem[]
  unmapped_requirements: GoalRequirement[]
  proof: string
}

/** Result of reading a JD WITHOUT creating a target — backs the review step. */
export interface GoalAnalysis {
  title: string
  related_roles: string[]
  requirements: GoalRequirement[]
  mapped_count: number
  unmapped_count: number
}

export const goalPathService = {
  /** Read a JD and report what Praxis detected. Persists nothing, so a learner who backs
   *  out of the review step leaves no goal behind. */
  async analyze(jdText: string, title?: string): Promise<GoalAnalysis> {
    const { data } = await apiClient.post<GoalAnalysis>("/goal-path/analyze", {
      jd_text: jdText,
      title: title || undefined,
    })
    return data
  },

  /** THE onboarding entry point: an outcome becomes an active goal and a journey.
   *  `interview_prep` / `job_switch` / `certification` send `source_text` (a JD or syllabus);
   *  `skill_enhancement` sends `technology_slug` and its requirements come from that
   *  technology's content graph — never from a synthesised job description. */
  async createFromIntent(payload: {
    goal_type: string
    title?: string
    source_text?: string
    technology_slug?: string
  }): Promise<GoalPath> {
    const { data } = await apiClient.post<GoalPath>("/goal-path/intent", payload)
    return data
  },

  /** Create a target from pasted JD text and return the freshly computed path. */
  async createFromJd(jdText: string, title?: string, goalType?: string, targetWeeks?: number): Promise<GoalPath> {
    const { data } = await apiClient.post<GoalPath>("/goal-path/jd", {
      jd_text: jdText,
      title: title || undefined,
      // ALWAYS send the intent the learner just confirmed. Omitting it makes the server fall
      // back to `user.goal` — their old onboarding answer — so a learner setting a job-switch
      // goal from this page silently got "Preparing for interviews" from months ago.
      goal_type: goalType || undefined,
      target_weeks: targetWeeks,
    })
    return data
  },

  /** The learner's latest target, RECOMPUTED against current evidence on every call — that
   *  recomputation is what makes the path adapt, so this is never cached client-side. */
  async current(): Promise<GoalPath> {
    const { data } = await apiClient.get<GoalPath>("/goal-path/current")
    return data
  },

  async generateGapDraft(goalId: string, skillId: string): Promise<{ lesson_id: string; title: string; status: string; review_status: string; published: boolean }> {
    const { data } = await apiClient.post(`/goal-path/${goalId}/content-gaps/${skillId}/generate`)
    return data
  },
}

/** One diagnostic question. The answer key is never sent to the client — an assessment that
 *  leaks it measures nothing. */
export interface DiagnosticItem {
  exercise_id: string
  question: string
  options: string[]
  skill_id: string | null
}

export interface DiagnosticPlan {
  has_goal: boolean
  goal_title?: string
  skills: { skill_id: string; skill_name: string; assessed: boolean; items_available: number; reason: string | null }[]
  next_item: DiagnosticItem | null
  /** fix-first-learner-onboarding D11. `nothing_to_assess` = Praxis had nothing it could ask,
   *  which is NOT the same as `complete`. Switch on this, not on `complete`. */
  status: DiagnosticStatus
  /** True only when `status === "complete"`; kept for older callers. */
  complete: boolean
  assessed_count?: number
  remaining_count?: number
  /** Where the next question sits: "question 2 of up to 3" on this skill. */
  current?: { skill_name: string; question_number: number; questions_max: number } | null
  /** The check as a whole. The number left is a range: answers decide when a skill is done. */
  progress?: {
    skills_done: number; skills_total: number
    answered: number; correct: number
    left_min: number; left_max: number
  }
  /** Required skills Praxis has no questions for yet, by name. */
  unassessable?: string[]
}

export type DiagnosticStatus = "in_progress" | "complete" | "nothing_to_assess"

/** One checked skill: the answers, and what they did to the plan. */
export interface SkillCheckResult {
  skill_id: string
  skill_name: string
  /** The goal path's own status, same vocabulary as `GoalSkillGap.status`. */
  status: string
  settled: boolean
  practised_since: boolean
  correct: number
  asked: number
  removed_lessons: { id: string; title: string }[]
  kept_lessons: { id: string; title: string }[]
  questions: { question: string; your_answer: string | null; correct_answer: string | null; is_correct: boolean }[]
}

export interface SkillCheckResults {
  skills: SkillCheckResult[]
  answered: number
  correct: number
  removed_lessons: number
}

export interface DiagnosticAnswer {
  is_correct: boolean
  correct_answer: string | null
  solution: string | null
  /** Set once this answer settled the skill. */
  skill_result: SkillCheckResult | null
  plan: DiagnosticPlan
}

export const diagnosticService = {
  /** Recomputed server-side on every call — there is no stored session to resume. */
  async plan(): Promise<DiagnosticPlan> {
    const { data } = await apiClient.get<DiagnosticPlan>("/diagnostic/plan")
    return data
  },
  async results(): Promise<SkillCheckResults> {
    const { data } = await apiClient.get<SkillCheckResults>("/diagnostic/results")
    return data
  },
  /** Graded server-side; returns the refreshed plan so the caller never re-derives progress.
   *  `null` = "I don't know". */
  async answer(exerciseId: string, answer: string | null): Promise<DiagnosticAnswer> {
    const { data } = await apiClient.post<DiagnosticAnswer>("/diagnostic/answer", { exercise_id: exerciseId, answer })
    return data
  },
}
