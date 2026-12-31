/*
 * Praxis924 — the journey-facts fallback for Mentor Notes (owner RULING 1, 2026-08-07).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * THE RULING, verbatim:
 *
 *   "When skill evidence is unavailable, Mentor Notes may speak from verified journey
 *    facts only. It must never infer skill or mastery."
 *
 *   Allowed:   lessons completed · streak · current lesson · remaining lessons · XP · level
 *   Forbidden: strengths · weaknesses · mastery · patterns · confidence · skill judgments
 *
 * WHY THIS IS NOT AN ADR 0026 VIOLATION. The register contract says Mentor Notes speaks
 * from evidence the engine decided on. A journey fact is not an inference dressed as one:
 * "3 lessons completed" is a count the learner can verify on the same screen. Nothing here
 * interprets, predicts, or judges — which is exactly why the engine's silence stays honest
 * while the card stops being empty.
 *
 * The real failure this replaces: after three completed lessons the card still said "I'll
 * start pointing out patterns as I gather more evidence" — true, but useless, because the
 * curriculum is not skill-tagged yet and that sentence will not change until it is.
 *
 * Every string below is a restatement of a number already rendered on the dashboard. If a
 * future edit wants to add warmth ("great streak!", "you're on a roll"), it does NOT belong
 * here — see RULING 3: Mentor Notes never encourages beyond what evidence proves.
 */

export interface JourneyFactsInput {
  /** Position within the learner's current scope, e.g. { name: "Python Basics", completed: 3, total: 9 }. */
  scopeName?: string | null
  completed?: number | null
  total?: number | null
  /** What `completed` counts. A requirement can be met without finishing any lesson. */
  counts?: "lessons" | "requirements"
  streakDays?: number | null
  /** The lesson the learner is continuing with — a name, never a judgement about it. */
  currentLessonName?: string | null
  xp?: number | null
  level?: number | null
}

/**
 * Zero or more plain factual lines. Empty array = say nothing; the caller keeps the
 * existing honest empty copy rather than inventing filler.
 *
 * Deliberately returns lines, not a paragraph: each one is independently verifiable, and a
 * reader can check any of them against the tiles beside it.
 */
export function journeyFacts(input: JourneyFactsInput): string[] {
  const lines: string[] = []
  const completed = input.completed ?? 0
  const total = input.total ?? 0
  const streak = input.streakDays ?? 0

  if (completed > 0 && input.counts === "requirements") {
    lines.push(`${completed} of ${total} goal requirements met.`)
  } else if (completed > 0) {
    lines.push(`${completed} ${completed === 1 ? "lesson" : "lessons"} completed${input.scopeName ? ` in ${input.scopeName}` : ""}.`)
  }
  // "N lessons remaining" is DELIBERATELY not here, even though the owner's sketch had it:
  // the progress section already says it ("One-third of Python Basics complete — 6 lessons
  // remaining"), and rendering it twice on one screen is the duplication RULING 2 set out
  // to reduce. One fact, one home — the count belongs to the tiles it interprets.
  // A streak is stated, never celebrated (RULING 3). One day is not a habit, and the card
  // that says so would be the one the owner called flattery.
  if (streak > 0) {
    lines.push(`${streak}-day streak.`)
  }
  if (input.currentLessonName) {
    lines.push(`Continuing with ${input.currentLessonName}.`)
  }
  if ((input.xp ?? 0) > 0 && (input.level ?? 0) > 0) {
    lines.push(`Level ${input.level} · ${input.xp} XP.`)
  }
  return lines
}

/**
 * The forbidden vocabulary, as data. Exported so it can be asserted against rather than
 * living only in a comment — a rule nothing can check is a rule that erodes.
 */
export const FORBIDDEN_IN_JOURNEY_FACTS = [
  "strength", "weakness", "mastery", "mastered", "pattern",
  "confidence", "confident", "struggling", "good at", "weak at",
] as const

/** True when a line claims something the engine has no evidence for. */
export function violatesJourneyFactRules(line: string): boolean {
  const l = line.toLowerCase()
  return FORBIDDEN_IN_JOURNEY_FACTS.some((w) => l.includes(w))
}
