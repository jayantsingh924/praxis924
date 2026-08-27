import { apiClient } from "./api-client"

export type GoalRequirement = {
  label: string
  priority: string
  source_terms: string[]
  mapped_skill_id: string | null
  mapped_skill_slug: string | null
  mapped_skill_name: string | null
  mapping_status: string
}

export type GoalSkillGap = {
  skill_id: string
  skill_slug: string
  skill_name: string
  requirement_label: string
  priority: string
  status: "already_strong" | "needs_validation" | "needs_learning"
  effective_mastery: number
  certainty: number
  attempts: number
  reason: string
}

export type GoalPathItem = {
  id: string
  action: "learn" | "validate" | "content_gap" | "skip"
  title: string
  skill_id: string | null
  skill_slug: string | null
  skill_name: string | null
  lesson_id: string | null
  lesson_title: string | null
  reason: string
  status: string
}

export type GoalPath = {
  goal_id: string
  source_type: string
  title: string
  summary: {
    required_skills: number
    already_strong: number
    needs_validation: number
    needs_learning: number
    content_gaps: number
    removed_lessons: number
    action_count: number
  }
  requirements: GoalRequirement[]
  gaps: GoalSkillGap[]
  path: GoalPathItem[]
  skipped: GoalPathItem[]
  unmapped_requirements: GoalRequirement[]
  proof: string
}

export const goalPathService = {
  current: (): Promise<GoalPath> => apiClient.get("/goal-path/current").then((r) => r.data),
}
