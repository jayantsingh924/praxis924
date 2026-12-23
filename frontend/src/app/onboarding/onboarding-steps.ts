/*
 * Praxis924 — onboarding step rules, kept pure so they can be tested without a browser.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

// Step 5 exists only for the intents that need a target document: a JD (interview / job
// switch) or an exam syllabus (certification). "Skill Enhancement" already answered its
// question at the track step — its requirements come from that technology's content graph,
// so asking it for a job description would mean inventing one.
export const NEEDS_TARGET_TEXT = new Set(["interview_prep", "job_switch", "certification"])
// Step 2 ("which track?") is the destination question ONLY for a technology-learning
// goal — for a role/exam goal the destination is the JD/target text (step 5), and Mentor
// OS derives which technologies it involves FROM that text. Forcing a technology-picker
// on every intent contradicted the product's own next screen ("paste the JD, Praxis
// decides") — same two-mode split as `onboarding_state.required_facts` on the backend.
export const NEEDS_TRACK = new Set(["skill_enhancement"])

/** Which question owns each required fact — used to RESUME at the first unanswered one.
 *  Keyed by the server's fact names so the two cannot drift apart silently. */
export const STEP_OF_FACT = {
  goal: 1,
  learning_track: 2,
  experience_level: 3,
  weekly_commitment: 4,
} as const

/** 7.4: the steps THIS learner will see, in order. Only a technology goal asks for a track
 *  (2); only a role/exam goal asks for a target text (5). Before a goal is picked, the
 *  technology shape is shown. */
export function stepsFor(goal: string): number[] {
  return [1, ...(NEEDS_TRACK.has(goal) || !goal ? [2] : []), 3, 4, ...(NEEDS_TARGET_TEXT.has(goal) ? [5] : [])]
}

/** 7.4: the step whose button says "Done" — the last one this goal asks. */
export function lastStepFor(goal: string): number {
  const steps = stepsFor(goal)
  return steps[steps.length - 1]
}

/** 7.3 resume order, pure so it can be tested: the first missing fact, else (every fact in,
 *  journey not built) the goal's last step — the target text for a role/exam goal, the
 *  commitment step for a technology goal. */
export function resumeStep(state: string, missing: string[], goal: string): number | null {
  if (state === "not_started" || state === "ready") return null
  const firstMissing = STEP_OF_FACT[missing[0] as keyof typeof STEP_OF_FACT]
  if (firstMissing) return firstMissing
  return NEEDS_TARGET_TEXT.has(goal) ? 5 : 4
}
