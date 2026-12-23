/*
 * Praxis924 — where a learner goes after verifying their email (fix-first-learner-onboarding 9.1).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
/** Where the button goes after a successful verify. Pure, so the e2e pure spec can pin it. */
export function verifyNextStep(signedIn: boolean, onboardingState?: string | null): { href: string; label: string } {
  if (!signedIn) return { href: "/login", label: "Sign in" }
  if (onboardingState === "ready") return { href: "/dashboard", label: "Continue your journey" }
  return { href: "/onboarding", label: "Set up your journey" }
}
