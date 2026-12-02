/*
 * Praxis924 — Lucy experiment arms.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The validation plan (docs/product/lucy-validation-plan.md §4) requires the prototype
 * to carry BOTH celebration forms, switchable, because Q1 is a real open question and
 * not a settled one:
 *
 *   The derivation says the body does not celebrate. C-3 requires celebration to state
 *   WHAT CHANGED, not how Lucy feels; A3 places attention on the person in the
 *   degrading direction regardless of valence. So celebration decomposes into language
 *   `stating` (the evidence) + body `referring` (the artefact that shows it).
 *
 *   The counter-evidence is real, on-domain, and points the other way: an animated
 *   tutor's visible flourish on a perfect score coincided with learners asking more
 *   questions and taking more intellectual risks.
 *
 *   Under P1 the law wins for now (the flourish finding is product research and
 *   informed no law). But it is a validation candidate, not a closed question — so the
 *   comparison arm is BUILT, defaulted OFF, and labelled.
 *
 * Q1's falsification condition, fixed here before any data exists: if affect-shaped
 * celebration measurably increases willingness to attempt hard things and evidence-
 * shaped does not, A3's scope is narrower than the Constitution assumes. That is a
 * §5.1 amendment to a LAW — not a grammar tweak, and not a quiet flag flip.
 */

/** Q1's two arms. `evidence` is the constitutional default; `affect` is the comparison. */
export type CelebrationArm = "evidence" | "affect"

/**
 * The affect arm is deliberately OFF unless explicitly switched on, and it is
 * explicitly opt-in per environment rather than per user session — a learner must
 * never land in the prohibited arm by accident.
 *
 * NEXT_PUBLIC_* is inlined at BUILD time (see CLAUDE.md), so this cannot be flipped on
 * a running production container. That is intentional: an experiment arm that can be
 * toggled at runtime is an experiment arm that will be toggled without pre-registration,
 * and §7 of the validation plan reports an unregistered experiment as Inconclusive.
 */
export function celebrationArm(): CelebrationArm {
  return process.env.NEXT_PUBLIC_LUCY_Q1_ARM === "affect" ? "affect" : "evidence"
}

/** True when the prohibited comparison arm is live — used to label it in the UI. */
export function isComparisonArm(): boolean {
  return celebrationArm() === "affect"
}
