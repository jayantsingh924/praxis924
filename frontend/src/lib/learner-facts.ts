/*
 * Praxis924 — the learner's own facts, in ONE vocabulary.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Onboarding asks these and Profile edits them (contract R4). Both read the labels from
 * here so the same choice cannot be worded two ways on two screens — the same rule
 * JOURNEY_ACTS enforces for the next action, applied one level down.
 *
 * Values mirror the server's closed sets (`onboarding_state.COMMITMENT_BANDS`,
 * `ExperienceLevel`). Adding a choice is a contract change on both sides, not a UI edit.
 */
export const GOAL_LABELS: Record<string, string> = {
  interview_prep: "Interview Preparation",
  skill_enhancement: "Skill Enhancement",
  job_switch: "Job / Tech Switch",
  certification: "Certification / Exam",
}

export const EXPERIENCE_CHOICES = [
  { value: "fresher", label: "Fresher" },
  { value: "1-3_years", label: "1–3 yrs" },
  { value: "3-5_years", label: "3–5 yrs" },
  { value: "senior", label: "Senior" },
] as const

/** R5 — bands, not hours. The Roadmap Service derives an estimate from the band. */
export const COMMITMENT_CHOICES = [
  { value: "2_3_hrs", label: "2–3 hrs a week" },
  { value: "4_6_hrs", label: "4–6 hrs a week" },
  { value: "7_10_hrs", label: "7–10 hrs a week" },
  { value: "10_plus_hrs", label: "10+ hrs a week" },
] as const
