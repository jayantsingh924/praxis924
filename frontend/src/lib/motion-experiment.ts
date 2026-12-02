/*
 * Praxis924 — motion experiment (owner ruling 2026-07-30). DASHBOARD ONLY.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * "Animate state changes, never decoration" needs a definition of CHANGE: the
 * difference between what the dashboard shows now and what this learner last SAW
 * — not what the server last computed. So the last-seen signature lives
 * client-side (localStorage, keyed per user so a shared browser never leaks one
 * learner's deltas into another's dashboard). A plain reload finds an identical
 * signature and animates nothing; only genuinely new evidence moves.
 *
 * Deliberately NOT a motion system: two storage helpers and nothing else. If the
 * owner review rejects the experiment, delete this file with the `motion-*` CSS.
 *
 * Callers read during render (client-only components, data arrives post-mount so
 * there is no SSR/hydration surface) and mark seen in an effect — read-then-mark
 * must stay two calls, or React StrictMode's double render would swallow the
 * "new" flag before paint.
 */

/** What the learner last saw under this key, or null if never recorded. */
export function readSeen(key: string): string | null {
  if (typeof window === "undefined") return null
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null
  }
}

/** Record what the learner is seeing now. Best-effort: storage failure (private
 *  mode, quota) just means the next visit animates again — never an error. */
export function markSeen(key: string, signature: string): void {
  if (typeof window === "undefined") return
  try {
    window.localStorage.setItem(key, signature)
  } catch {
    /* best-effort */
  }
}
