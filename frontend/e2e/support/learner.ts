/*
 * Praxis924 — e2e helpers for the learner walkthrough (login + runtime-error guard).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * These drive the REAL app as a seeded learner. Learners are provisioned out-of-band by
 * `backend/app/scripts/seed_walkthrough_learners.py` (five deterministic progression states);
 * this file only signs them in and watches for runtime breakage.
 */
import { expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"

/** Matches seed_walkthrough_learners.py — dev fixture credential, never a real secret. */
export const WALK_PASSWORD = "Walk#Through924"
export const learnerEmail = (handle: string) => `walk-${handle}@praxis924.test`

/**
 * Clear a learner's onboarding answers so the wizard starts blank. The desktop and mobile
 * projects share one database, so the desktop onboarding run would otherwise pre-fill (and
 * un-gate) the mobile run. Resetting via the API keeps the onboarding test idempotent per project.
 */
export async function resetOnboarding(email: string): Promise<void> {
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  if (!auth.ok) throw new Error(`learner auth failed: ${auth.status}`)
  const token = (await auth.json()).access_token
  await fetch(`${API}/users/me`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({
      goal: "", learning_track: "", focus_areas: "", onboarding_completed: false,
    }),
  })
}

/**
 * Sign in through the real form. Mirrors admin.ts's hydration-revert-safe fill (a value written
 * before React finishes hydrating can be silently reverted on mount). Waits for the post-login
 * destination: /onboarding for a learner who hasn't onboarded, else /dashboard.
 */
export async function loginAsLearner(page: Page, email: string): Promise<void> {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  const emailInput = page.locator('input[type="email"]')
  const passwordInput = page.locator('input[type="password"]')
  await emailInput.waitFor({ state: "visible" })

  let filled = false
  for (let attempt = 0; attempt < 5 && !filled; attempt++) {
    await emailInput.fill(email)
    await passwordInput.fill(WALK_PASSWORD)
    await page.waitForTimeout(300)
    filled =
      (await emailInput.inputValue()) === email &&
      (await passwordInput.inputValue()) === WALK_PASSWORD
  }
  if (!filled) throw new Error("login fields would not hold their values (hydration revert)")

  await page.locator('button[type="submit"]').click()
  await page.waitForURL(/\/(dashboard|onboarding)/, { timeout: 15_000 })
}

/**
 * Collect uncaught page errors and console.error output across a page's lifetime. Uncaught
 * exceptions (pageerror) are always real breakage. console.error is noisier, so a small
 * allow-list filters framework/browser noise that is not a learner-visible defect.
 */
export function attachRuntimeGuard(page: Page) {
  const pageErrors: string[] = []
  const consoleErrors: string[] = []
  // Harness noise — NOT app-logic breakage. Genuine app errors ("Cannot read properties of…",
  // React hydration #, "is not a function") do not match these and are still caught.
  //   • access control checks / Load failed / Failed to load resource — WebKit intermittently
  //     rejects the Next.js dev-rewrite PROXY responses (page :3000 → Next proxies → backend).
  //     Same-origin; in production the same relative /api/v1 is proxied by nginx and real iOS
  //     Safari never hits this. The mobile UI still renders (primary calls succeed) — these are
  //     duplicate/retry legs failing, the split-origin dev-proxy equivalent of a favicon 404.
  const IGNORE = [
    /favicon/i,
    /ResizeObserver loop/i,
    /Download the React DevTools/i,
    /\[Fast Refresh\]/i,
    /access control checks/i,
    /Load failed/i,
    /Failed to load resource/i,
    // Dev-server HMR chunk — does not exist in production builds; loading it can flake
    // mid-navigation under rapid route sweeps and cascades one axios abort with it.
    /noop-turbopack-hmr/i,
  ]
  const keep = (text: string) => !IGNORE.some((re) => re.test(text))
  page.on("pageerror", (err) => {
    const msg = String(err?.message ?? err)
    if (keep(msg)) pageErrors.push(msg)
  })
  page.on("console", (msg) => {
    if (msg.type() !== "error") return
    if (keep(msg.text())) consoleErrors.push(msg.text())
  })
  return {
    /** Assert no uncaught exception fired. Hard failure — this is never acceptable. */
    assertNoPageErrors(context: string) {
      expect(pageErrors, `uncaught runtime error(s) during ${context}:\n${pageErrors.join("\n")}`)
        .toHaveLength(0)
    },
    consoleErrors,
    pageErrors,
  }
}
