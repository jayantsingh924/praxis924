/*
 * Praxis924 — what the progress numbers MEAN (dogfood D9 / owner D-UX-07).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The tiles showed "3/9 · Level 3 · 800 XP · Streak 3" and the owner's reaction was the
 * right one: *"Ye numbers hain. Lekin user ka dimag puchta hai: iska matlab?"*
 *
 * This turns the SAME numbers into a sentence. It invents nothing — every clause is a
 * restatement of a value already on screen, which is the only reason it can be trusted:
 * a line that claimed more than the tiles would be the platform contradicting its own
 * data on one screen, the bug class the zero-state ruling already exists to prevent.
 *
 * Deliberately NOT here: streak encouragement ("building consistency" for a 1-day
 * streak reads as flattery), predictions, or anything requiring skill-attributed
 * evidence — that is Mentor Notes' register, and it is empty until content is tagged.
 */

export interface ProgressScope {
  /** Human name of the scope the tile is counting — e.g. "Python Basics". */
  name?: string | null
  scope?: string | null
  completed?: number | null
  total?: number | null
}

/** Plain-language fractions. Beyond these, a percentage says it better. */
function fractionPhrase(completed: number, total: number): string | null {
  if (completed <= 0 || total <= 0 || completed >= total) return null
  const ratios: [number, number, string][] = [
    [1, 4, "A quarter"],
    [1, 3, "One-third"],
    [1, 2, "Half"],
    [2, 3, "Two-thirds"],
    [3, 4, "Three-quarters"],
  ]
  for (const [num, den, phrase] of ratios) {
    // Exact multiples only — "one-third" of 9 is 3, and saying it about 4 would be a
    // small lie told confidently. Anything else falls through to a percentage.
    if (den !== 0 && total % den === 0 && completed === (total / den) * num) return phrase
  }
  return null
}

/**
 * One sentence explaining the position tile, or null when there is nothing honest to
 * say (no scope, no lessons, or nothing started yet — the zero state has its own copy).
 */
export function progressMeaning(p: ProgressScope | null | undefined): string | null {
  if (!p) return null
  const completed = p.completed ?? 0
  const total = p.total ?? 0
  if (total <= 0) return null
  if (completed <= 0) return null      // zero state owns this screen, not us

  const where = p.scope === "platform" || !p.name ? null : p.name
  const remaining = Math.max(0, total - completed)

  if (remaining === 0) {
    return where ? `You've completed all of ${where}.` : "You've completed everything here."
  }

  const fraction = fractionPhrase(completed, total)
  const share = fraction
    ? `${fraction} of ${where ?? "this path"} complete`
    : `${Math.round((completed / total) * 100)}% of ${where ?? "this path"} complete`

  const left = remaining === 1 ? "1 lesson remaining" : `${remaining} lessons remaining`
  return `${share} — ${left}.`
}
