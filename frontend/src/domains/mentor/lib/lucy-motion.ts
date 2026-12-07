/*
 * Praxis924 — the Intent layer: (body state × intent) → motion.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * This is the layer the state model named as a forward reference and deliberately did
 * not write:
 *
 *     Law → Grammar → Semantic State → INTENT → Motion
 *
 * BOUNDARIES (owner directive, Motion Pass V1 — the behavioural layer is frozen):
 *   - Motion may make an existing state more legible. It may NEVER change meaning.
 *   - Motion may not introduce a new state or imply a new intention.
 *   - Every motion below maps to a (body, intent) pair that already exists.
 *   - Target is STATE READABILITY, not charm: without reading any text, the learner
 *     should be able to tell waiting from looking from referring from unavailable.
 *
 * Nothing here may be reached by a timer that changes state — timers inside a state are
 * presentation; timers that move Lucy between states are prohibited (T-4, S-3).
 */

import type { BodyState } from "./lucy-state"
import type { AttentionIntent } from "../store/use-lucy-store"

export interface LucyMotion {
  /** Breathing period. Slower = settled, quicker = engaged. Never absent while alive. */
  breatheMs: number
  /** Vertical posture, 0 = settled low (composed), 1 = upright/alert. */
  posture: number
  /** Head tilt in degrees. Only non-zero where something is genuinely being parsed. */
  tilt: number
  /**
   * Horizontal head turn toward what she is attending to, in px.
   *
   * Added after the first readability pass FAILED: at 56px with a 3px posture delta,
   * `present`, `guarding` and `following` were visually identical — only `thinking` was
   * distinguishable, and only because it has marks. Orientation is already the body
   * register's primary vocabulary (A-1, §6.3); this amplifies that existing claim so it
   * survives the size, and introduces no new meaning.
   */
  turn: number
  /** Where the eyes point. */
  gaze: "ahead" | "work" | "learner"
  /**
   * The documented canine referential act: object → learner → object. Admitted ONLY for
   * `referring`, because that is the one state whose meaning IS "this thing, with you".
   * Using it anywhere else would be importing a gesture with no true referent (§6.3).
   */
  gazeAlternates: boolean
  /** Small label used by the dev inspector, never shown to a learner. */
  reads: string
}

const BASE: LucyMotion = {
  breatheMs: 4200,
  posture: 0.5,
  tilt: 0,
  turn: 0,
  gaze: "ahead",
  gazeAlternates: false,
  reads: "here",
}

export function motionFor(body: BodyState, intent: AttentionIntent | null): LucyMotion {
  switch (body) {
    // "I am here; nothing specific is under attention." Slowest breathing, neutral
    // posture, no tilt — the floor state must not look like it is doing something.
    case "present":
      return { ...BASE, reads: "here" }

    case "attending":
      switch (intent) {
        // Holding the protected silence while the learner works (S-2). Settled stillness
        // is a TRAINED achievement in a working dog, not slumping — so this reads as
        // composed and low, with the slowest breathing of any attending state. It must
        // never look bored or asleep: that would be a state Lucy does not have.
        case "guarding":
          return { ...BASE, breatheMs: 5600, posture: 0.05, tilt: 0, turn: 2, gaze: "work", reads: "with you, quiet" }

        // Tracking the specific thing the learner is on. Head tilt is admitted here
        // because something is genuinely being parsed — the ethology ties tilt to
        // attention/word-processing, never to confusion or cuteness.
        case "following":
          return { ...BASE, breatheMs: 3400, posture: 0.8, tilt: -13, turn: 6, gaze: "work", reads: "watching the work" }

        // On a learning surface before a specific object exists. Upright and ready,
        // but no tilt — there is nothing yet to parse, so claiming otherwise would be
        // false in the presence channel.
        case "preparing":
          return { ...BASE, breatheMs: 3600, posture: 1, tilt: 0, turn: 0, gaze: "ahead", reads: "ready" }

        default:
          return { ...BASE, posture: 0.65, turn: -3, gaze: "learner", reads: "attending" }
      }

    // Real computation is running (the store refuses this state otherwise). Quicker
    // breathing is the honest signal: something inside is working.
    case "thinking":
      return { ...BASE, breatheMs: 1500, posture: 0.55, tilt: -5, turn: 3, gaze: "work", reads: "working on it" }

    // Looking at the artefact a statement is about. This is the one state that earns
    // gaze alternation, and the alternation IS the provenance signal (M-1/A9): the
    // learner sees WHAT she means at the moment she means it.
    case "referring":
      return {
        ...BASE,
        breatheMs: 3200,
        posture: 0.9,
        tilt: -16,
        turn: 8,
        gaze: "work",
        gazeAlternates: true,
        reads: "pointing at this",
      }

    // Shown as a state, never as silence (V-4). No breathing: the absence of the one
    // continuous signal is what makes "not available" legible without any text.
    case "unavailable":
      return { ...BASE, breatheMs: 0, posture: 0.3, tilt: 0, turn: 0, gaze: "ahead", reads: "unavailable" }

    case "dismissed":
      return { ...BASE, breatheMs: 0, reads: "dismissed" }
  }
}
