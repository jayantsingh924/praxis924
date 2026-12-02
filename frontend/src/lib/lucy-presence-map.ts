/*
 * Praxis924 — the Lucy Presence Map, as code (docs/product/lucy-presence-map.md §0–§2a).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * THE RULE THIS FILE ENFORCES:
 *
 *     No screen may select a Lucy expression directly. Screens express MENTOR STATE,
 *     not artwork. The presence map resolves the artwork.
 *
 * `<LucyExpression expression="celebration">` in a surface component is a violation
 * even when the mapping happens to be correct today: it copies one row of the map into
 * a call site, so the day a state changes its expression, thirty screens need touching
 * instead of one table. Surfaces call `expressionFor(mentorState)`; only this file may
 * name an expression.
 *
 * This is a PROJECTION of the frozen doc table — edit the doc first, then mirror it
 * here. The doc is the decision; this file is the decision made executable.
 */
import type { LucyExpressionName } from "../components/lucy-expression"

/** The mentor-state vocabulary (presence map §1, column one). Semantic, never visual. */
export type MentorState =
  | "idle"
  | "greeting"
  | "daily_plan"
  | "lesson_intro"
  | "explaining"
  | "learner_stuck"
  | "diagnosing"
  | "awaiting_answer"
  | "challenge_failed"
  | "low_confidence"
  | "after_exercise"
  | "lesson_complete"
  | "milestone"
  | "unprompted_question"
  | "setup_complete"

export interface PresenceRow {
  expression: LucyExpressionName
  tone:
    | "silent" | "warm" | "calm" | "confident" | "curious" | "patient"
    | "supportive" | "steady" | "joyful" | "proud" | "interested"
  /** HARD CAP on lines of copy, not a target. 0 = present and silent — a state, not an omission (A7). */
  maxLines: 0 | 1 | 2
}

/** §1 — one expression per mentor state. No state gets two; no expression is decorative. */
export const PRESENCE_MAP: Record<MentorState, PresenceRow> = {
  idle: { expression: "neutral", tone: "silent", maxLines: 0 },
  greeting: { expression: "welcome", tone: "warm", maxLines: 2 },
  daily_plan: { expression: "focus", tone: "calm", maxLines: 1 },
  lesson_intro: { expression: "teaching", tone: "confident", maxLines: 2 },
  explaining: { expression: "teaching", tone: "confident", maxLines: 2 },
  learner_stuck: { expression: "thinking", tone: "curious", maxLines: 1 },
  diagnosing: { expression: "thinking", tone: "curious", maxLines: 1 },
  // B4's protected interval — a hint, a rephrase or an encouragement here removes the instrument.
  awaiting_answer: { expression: "listening", tone: "patient", maxLines: 0 },
  challenge_failed: { expression: "concern", tone: "supportive", maxLines: 2 },
  low_confidence: { expression: "concern", tone: "supportive", maxLines: 1 },
  after_exercise: { expression: "encouraging", tone: "steady", maxLines: 1 },
  // celebration/success require DEMONSTRATED capability change (§2.3) — the caller must
  // hold evidence before entering these states; with nothing true to say, use `idle`.
  lesson_complete: { expression: "celebration", tone: "joyful", maxLines: 1 },
  milestone: { expression: "success", tone: "proud", maxLines: 1 },
  unprompted_question: { expression: "curious", tone: "interested", maxLines: 1 },
  // Owner ruling 2026-07-30: the one sanctioned celebration WITHOUT a capability-change
  // gate — completing setup is a relationship milestone (the first-meeting payoff), not
  // a learning claim, so C-1's evidence condition does not apply to it.
  setup_complete: { expression: "celebration", tone: "warm", maxLines: 2 },
}

/** The only sanctioned way for a surface to obtain a Lucy expression. */
export function expressionFor(state: MentorState): LucyExpressionName {
  return PRESENCE_MAP[state].expression
}

/**
 * `GET /mentor/presence` speaks a DELIVERY vocabulary (`lead`: which facet Lucy surfaces
 * now); this file speaks a MENTOR-STATE one. The bridge lives here rather than at the call
 * site for the same reason the map does: a surface translating `lead` itself is one row of
 * this table copied into a component, and the two drift the day a lead is added.
 *
 * `celebration` maps to `milestone`, not `lesson_complete` — the backend raises that lead
 * only when a milestone continuity note exists, so the evidence §2.3 demands is already
 * held by the payload. `warming_up` is `greeting`, not `idle`: a learner Lucy cannot yet
 * guide is exactly who she should introduce herself to honestly, and `greeting_seed` in
 * that state carries the "I'm still learning how you learn" line rather than a fake plan.
 *
 * Anything unrecognised — including the `warning`/`recap` leads named in the backend's
 * docstring but never emitted — falls to `idle`, whose row is `maxLines: 0`. An unknown
 * lead therefore renders Lucy PRESENT AND SILENT rather than guessing a tone, which is the
 * safe direction: a wrong expression is a lie about how she feels about your work.
 */
export function mentorStateForLead(lead: string): MentorState {
  switch (lead) {
    case "warming_up":
      return "greeting"
    case "celebration":
      return "milestone"
    case "focus":
      return "daily_plan"
    default:
      return "idle"
  }
}

/**
 * §2a — settle rules. NEUTRAL IS HOME (owner, 2026-07-30): Lucy is never continuously
 * expressive — every expression is a moment, and when its mentor state passes, she
 * returns to `neutral`. The sustained/expressive distinction is about WHEN the moment
 * passes, not where it lands: `teaching` holds for as long as the explaining state
 * holds; `celebration` is one beat. Both come home.
 *
 * She never chains one expressive display into another — the visual analogue of B2's
 * "no chained statements" and A1's stable care signal. Sequences like concern →
 * encouraging or thinking → teaching are legitimate, but each leg is its own
 * mentor-state transition (a new attempt, an explanation starting) — never an
 * expression-to-expression jump. Callers invoke this ONLY when the mentor state has
 * actually ended; while a state holds, its expression holds.
 */
export function settleExpression(e: LucyExpressionName): LucyExpressionName {
  void e
  return "neutral"
}
