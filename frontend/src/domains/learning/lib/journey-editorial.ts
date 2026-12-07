// Praxis924 — the Journey's editorial model (ADR 0031 Am.2). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.

/**
 * "Every learner-facing surface owns its editorial model" (owner, 2026-08-08).
 *
 * This file IS the Journey's model, kept apart from the component that renders it —
 * not for tidiness, but because it is the thing that must be testable. The backend
 * says what EXISTS (a whole track); this decides what deserves the learner's eye.
 * v1 had no such layer, so `journey_paths()` growing meant the UI growing, and the
 * page slid into being a curriculum browser without anyone choosing that.
 *
 * Pure and React-free on purpose: `journey-editorial.spec.ts` exercises it with
 * synthetic tracks far longer than any seeded curriculum, which is the only way the
 * caps get real coverage — the dev track has four paths, too few to overflow them.
 */

export type JourneyStop = {
  path: string
  name: string
  done: number
  total: number
  completed: boolean
  identity?: string
  identity_future?: string
}

/** The learner's neighbourhood, not the catalogue. The Library owns "everything". */
export const PAST_CAP = 2
export const FUTURE_CAP = 3

export type JourneySplit = {
  past: JourneyStop[]
  current: JourneyStop | null
  future: JourneyStop[]
}

/**
 * CL-1 — membership is EARNED, never positional.
 *
 * v1 read `stops.slice(0, idx)` as "the past", so any stop that merely *sorted*
 * before the chapter rendered as settled history — including paths the learner had
 * never opened, shown with their real "0 of 6". The tick had already been fixed to be
 * earned; the classification around it had not, which is the same lie one level up.
 *
 * A stop is past **iff it is completed**. An unfinished stop is road ahead, wherever
 * the curriculum happens to sort it.
 */
export function splitJourney(stops: JourneyStop[], currentPathName: string | null): JourneySplit {
  let idx = currentPathName ? stops.findIndex((s) => s.name === currentPathName) : -1
  // A stop with `total === 0` is a CONTENT GAP — a required stop Praxis has no lesson for
  // yet, never something the learner can act on today. Picking one as THE CHAPTER (found
  // 2026-08-27: "Agentic AI" became the hero chapter purely because it sorted first,
  // while "Today" still described a different, actionable skill entirely — the header and
  // the body told two different stories on the same screen) is worse than the plain
  // "future" list's identical-looking-stop problem, because the chapter is the one place
  // the page claims "this is what you're doing now". Skip content gaps when choosing the
  // chapter; they still render as future stops (with their own "not teachable yet" marker).
  if (idx < 0) idx = stops.findIndex((s) => !s.completed && s.total > 0)
  // Every remaining stop is a content gap (or the track only ever had gaps) — falling
  // through to ANY unfinished stop beats crashing on `current === null` (CL-6).
  if (idx < 0) idx = stops.findIndex((s) => !s.completed)
  if (idx < 0) idx = stops.length - 1
  const current = stops[idx] ?? null

  const done = stops.filter((s, i) => i !== idx && s.completed)
  const ahead = stops.filter((s, i) => i !== idx && !s.completed)

  return {
    // The most recent finished work, kept in curriculum order so the spine still
    // reads top-to-bottom: older above, the freshest win nearest the chapter.
    past: done.slice(-PAST_CAP),
    current,
    // CL-4: what is cut is CUT. Nothing renders shorter, nothing renders greyer —
    // a "+14 more" affordance would re-open the exact door this amendment closes.
    future: ahead.slice(0, FUTURE_CAP),
  }
}
