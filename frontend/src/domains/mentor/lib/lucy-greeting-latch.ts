/*
 * Praxis924 — when Lucy's entry-point greeting is allowed to speak.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Owner ruling (2026-08-02, screen rules §5): the greeting is EVENT-DRIVEN, not page-driven.
 *
 *   - Once on the first meaningful entry of the DAY. Not per surface (dashboard → learn →
 *     practice would greet three times and read as nagging), and not per session (a browser
 *     refresh re-greeting is the tell of a scripted widget rather than someone who remembers
 *     you were just here).
 *   - Again, once, if a genuinely high-value mentor event lands later the same day — today
 *     that means `lead === "celebration"`, which the backend raises only when a milestone
 *     continuity note exists. It is evidence, not a mood.
 *
 * This is the mechanism that keeps screen-rules §3.2 satisfied: a widget waits in a corner
 * to be needed, a mentor speaks first when there is something true to say and is quiet
 * otherwise. Remove the latch and the bubble becomes furniture — at which point the §5
 * amendment lapses and the launcher owes a return to MessageSquare.
 */

/** The distinct reasons Lucy may open her mouth in a day. One greeting each, at most. */
export type GreetingToken = "daily" | "celebration"

interface StoredLatch {
  day: string
  seen: GreetingToken[]
}

const KEY_PREFIX = "praxis.lucy.greeting."

/**
 * The LOCAL calendar day, deliberately — unlike `lucy_usage`'s per-UTC-day turn counter.
 * A quota is an accounting boundary and UTC keeps it unambiguous; a greeting is a social
 * one, and "the first time I saw you today" has to mean the learner's today. For IST that
 * is a ~5.5h difference, i.e. a UTC rollover would re-greet mid-morning.
 */
export function localDayKey(now: Date = new Date()): string {
  const y = now.getFullYear()
  const m = String(now.getMonth() + 1).padStart(2, "0")
  const d = String(now.getDate()).padStart(2, "0")
  return `${y}-${m}-${d}`
}

function read(userId: string): StoredLatch | null {
  try {
    const raw = window.localStorage.getItem(KEY_PREFIX + userId)
    if (!raw) return null
    const parsed = JSON.parse(raw) as StoredLatch
    if (typeof parsed?.day !== "string" || !Array.isArray(parsed?.seen)) return null
    return parsed
  } catch {
    // Private mode, a quota'd store, or hand-corrupted JSON. Treated as "nothing recorded".
    return null
  }
}

/**
 * Storage is keyed per user because one browser holds several accounts (the seeded admin
 * and the demo learner share this machine constantly) — a shared key would let one learner's
 * greeting silence another's.
 *
 * FAILS OPEN. If localStorage is unavailable the greeting shows: the component is mounted
 * once in the dashboard layout and survives client-side navigation, so failing open costs at
 * most one greeting per hard reload, while failing closed would mute Lucy permanently for
 * anyone browsing privately — and a silent face is precisely the support-bot avatar §5
 * forbids.
 */
export function shouldGreet(
  userId: string,
  token: GreetingToken,
  now: Date = new Date(),
): boolean {
  const stored = read(userId)
  if (!stored) return true
  if (stored.day !== localDayKey(now)) return true // a new day resets every token
  return !stored.seen.includes(token)
}

/** Record that `token` has been spent for today. Silent on failure — see shouldGreet. */
export function markGreeted(
  userId: string,
  token: GreetingToken,
  now: Date = new Date(),
): void {
  const today = localDayKey(now)
  const stored = read(userId)
  const seen =
    stored && stored.day === today ? Array.from(new Set([...stored.seen, token])) : [token]
  try {
    window.localStorage.setItem(KEY_PREFIX + userId, JSON.stringify({ day: today, seen }))
  } catch {
    /* nothing to do — the greeting simply may repeat on the next hard reload */
  }
}
