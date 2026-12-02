/*
 * Praxis924 — Recommendation Policy framing (TP-4/TP-7): the ONE home for practice copy.
 * The API ships facts (rung, provisional, reason codes); every learner-facing sentence on
 * the practice surfaces derives here, so wording can iterate without an API change and the
 * ratified copy rules (D-1: no diagnostic language below the soft rung; D-3: provisional
 * evidence reads as an early signal, never as established mastery) have exactly one
 * enforcement point. Never render the word "weak" below the Firm rung.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { PracticeSkill, ReasonCode } from "../services/practice-service"

/** Short state label for a skill card badge — claim strength ≤ evidence strength. */
export function rungBadge(s: PracticeSkill): { label: string; tone: "neutral" | "info" | "good" | "great" } {
  if (!s.attempts || s.rung === "silent") return { label: "Unexplored", tone: "neutral" }
  if (s.rung === "soft") return { label: "Building", tone: "info" }
  if (s.rung === "firm") return { label: s.provisional ? "Firm · quiz-based" : "Firm", tone: "good" }
  return { label: "Mastery", tone: "great" }
}

/** One-line framing under the skill name (D-1/D-3 compliant). */
export function framingLine(s: PracticeSkill): string {
  if (s.reason_codes.includes("NO_EVIDENCE"))
    return "Not explored yet — try a challenge to find out where you stand."
  if (s.reason_codes.includes("BUILDING_EVIDENCE"))
    return "We'd like a little more evidence before drawing conclusions — keep going."
  if (s.reason_codes.includes("DECAY_REVIEW"))
    return "You learned this before, but it's fading — a short review will restore it."
  if (s.reason_codes.includes("WEAK_SKILL"))
    return "The evidence says this needs practice — a good place to focus."
  if (s.reason_codes.includes("NO_CHALLENGE_EVIDENCE"))
    return "Early signal looks strong — confirm it in code."
  return "On track — practice here to keep it sharp."
}

/** "Why am I seeing this?" sentences (E1) — rendered from reason codes only. */
const WHY: Record<ReasonCode, (s: PracticeSkill) => string> = {
  NO_EVIDENCE: () => "You haven't attempted anything on this skill yet.",
  BUILDING_EVIDENCE: (s) =>
    `You have ${s.attempts} attempt${s.attempts === 1 ? "" : "s"} so far — below the threshold where we draw conclusions.`,
  WEAK_SKILL: () => "Your recent evidence on this skill is below the mastery bar.",
  NO_CHALLENGE_EVIDENCE: () => "All evidence so far comes from quizzes — no coding challenge completed yet.",
  DECAY_REVIEW: () => "This skill has decayed below the review threshold since you last practised it.",
  ON_TRACK: () => "Your evidence here is solid — practice keeps it that way.",
}

export function whyLines(s: PracticeSkill): string[] {
  return s.reason_codes.map((c) => WHY[c]?.(s)).filter(Boolean) as string[]
}

/** E3: header copy for a learner with no evidence anywhere — discovery, never blankness. */
export const EXPLORE_HEADER = "Explore these topics to start building evidence."
