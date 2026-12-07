/*
 * Praxis924 — beta transparency banner persistence (local only).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Placement rule (Experience Manifesto): show where learners ORIENT themselves,
 * not where they CONCENTRATE (lesson, practice, full-screen chat).
 *
 * Versioned dismiss key: bump `v1` → `v2` when copy changes materially so users
 * who dismissed an old banner see the new message once; same version never returns.
 */

/** Bump suffix (v1 → v2) to re-show after a significant copy change. */
export const BETA_BANNER_DISMISS_KEY = "praxis924.beta-banner.dismissed.v1"

/** Deep-focus routes — no banner (extra chrome reduces confidence). */
export function shouldShowBetaBanner(pathname: string | null): boolean {
  if (!pathname) return true
  if (pathname.startsWith("/learn/lessons/")) return false
  if (pathname === "/practice" || pathname.startsWith("/practice/")) return false
  if (pathname === "/chat" || pathname.startsWith("/chat/")) return false
  return true
}

export function isBetaBannerDismissed(): boolean {
  if (typeof window === "undefined") return true
  try {
    return window.localStorage.getItem(BETA_BANNER_DISMISS_KEY) === "1"
  } catch {
    return false
  }
}

export function dismissBetaBanner(): void {
  try {
    window.localStorage.setItem(BETA_BANNER_DISMISS_KEY, "1")
  } catch {
    // Fail open: if storage is blocked the banner may reappear next visit.
  }
}
