/*
 * Praxis924 — one source of truth for the "you are about to regenerate" warning.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Three places start a generation run — the lesson detail header, the lesson-row
 * icon, and the framework toolbar's bulk/all actions. Only the first was guarded,
 * and its copy lived inline, so the other two shipped unguarded and any wording
 * fix would have had to be made three times.
 *
 * WHAT REGENERATION ACTUALLY DESTROYS (this is why the old copy was wrong):
 * it used to say "replaces ALL sections and exercises ... cannot be undone".
 * After Stages 1 and 2 of preserve-exercise-attempts-on-regeneration that is no
 * longer true and overstates the danger:
 *
 *   - Learner attempt history survives. `exercise_attempts.exercise_id` is
 *     ON DELETE SET NULL (Stage 1), and regeneration no longer deletes exercise
 *     rows at all — it upserts them by (lesson_id, slot_key) (Stage 2).
 *   - Exercise rows keep their identity, so attempts stay attached to the slot
 *     they were answered against.
 *
 * What IS genuinely replaced is AUTHORING work: section prose and exercise
 * wording are overwritten with freshly generated text, including any manual
 * edits. That — not learner data — is what the confirmation protects, and saying
 * so plainly is more useful than a vague "cannot be undone".
 *
 * These are pure functions returning `string | null` (null = nothing worth
 * confirming) so the decision can be reasoned about and tested without mounting
 * a component.
 */

export type LessonGenerationStatus = "pending" | "generating" | "generated" | "failed"
export type LessonPublishStatus = "draft" | "optimized" | "published"

export interface RegenerateTarget {
  generation_status: LessonGenerationStatus
  status: LessonPublishStatus
}

/**
 * A lesson has authoring work to lose only once it has been generated. A
 * `pending` lesson has nothing yet, and a `failed` one has nothing usable — both
 * stay frictionless on purpose, because first-time generation is the common case
 * and a confirmation there is pure noise.
 */
export function hasContentAtRisk(target: RegenerateTarget): boolean {
  return target.generation_status === "generated" || target.status === "published"
}

const PRESERVED = "Learner progress and attempt history are preserved."

/**
 * Joins non-empty lines with a blank line between the question and the detail.
 * Built this way rather than `[...].filter(Boolean).join("\n")` because that
 * strips the intentional blank-line separators along with the conditional ones,
 * collapsing the message into an unreadable block.
 */
function paragraphs(...blocks: (string | false | null)[]): string {
  return blocks.filter((b): b is string => Boolean(b)).join("\n\n")
}

/** Confirmation for regenerating ONE lesson, or null when it needs no guard. */
export function regenerateLessonWarning(target: RegenerateTarget): string | null {
  if (!hasContentAtRisk(target)) return null

  const live = target.status === "published"
  // A published lesson generates into a DRAFT — the backend refuses to let AI overwrite
  // published work — so the copy promises what actually happens instead of warning about
  // a destruction that can no longer occur. Fear was the old dialog's real output.
  // A published lesson generates into a DRAFT — the live lesson cannot change and no
  // learner can see the result — so there is nothing to confirm. A dialog in front of a
  // safe action only teaches authors to fear the button; the Workspace banner is what
  // tells them the draft arrived. Confirmations are for destruction, not for work.
  if (live) return null
  return paragraphs(
    "Regenerate this lesson?",
    "Its sections and exercise wording will be replaced with newly generated content, including any manual edits.\n" +
      PRESERVED +
      "\n✓ The current version is saved to Version history first, so you can restore it.",
  )
}

/**
 * Confirmation for a bulk run. Names both counts because they answer different
 * questions: how much work is about to be redone, and how much of it is live in
 * front of learners right now.
 */
export function regenerateBulkWarning(targets: RegenerateTarget[]): string | null {
  const atRisk = targets.filter(hasContentAtRisk)
  if (atRisk.length === 0) return null

  const publishedCount = atRisk.filter((t) => t.status === "published").length
  const one = atRisk.length === 1

  return paragraphs(
    `Regenerate ${atRisk.length} already-generated ${one ? "lesson" : "lessons"}?`,
    publishedCount > 0 &&
      (one
        ? "It is published and live to learners."
        : `${publishedCount} of them ${publishedCount === 1 ? "is" : "are"} published and live to learners.`),
    `${one ? "Its" : "Their"} sections and exercise wording will be replaced with newly generated content, including any manual edits.\n` +
      PRESERVED,
  )
}
