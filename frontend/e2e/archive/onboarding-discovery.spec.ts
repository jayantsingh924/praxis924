/*
 * Praxis924 — ONBOARDING DISCOVERY (ARCHIVED 2026-08-02): does runtime agree with the audit?
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * ── ARCHIVED, AND IT PASSED ────────────────────────────────────────────────────────────
 * Excluded from runs (playwright.config.ts `testIgnore`) and kept as the record of what was
 * actually true on 2026-08-02. Its purpose was served exactly as designed: F1/F2 and F5/F6
 * began FAILING once Phase 3 landed, which was written down in advance as the signal that
 * the fixes were real, not as a regression.
 *
 * Superseded by `e2e/onboarding-regression.spec.ts`, which re-states each finding as its
 * inverse and names the finding it descends from. F7 was not inverted — it was a finding,
 * not a defect (owner rulings R1/Q2).
 *
 * NOT an acceptance suite. Every check here asserts what the product does TODAY, so a
 * PASS means "the audit is right about this", not "this behaviour is good". Several of
 * these assertions describe defects on purpose — they exist so Phase 2 starts from
 * confirmed facts instead of a careful reading.
 *
 * WHY (owner, 2026-08-02): in the Journey Authority arc the browser caught two
 * architecture bugs a source audit could not — one where the code and its own tests
 * shared an invented payload shape, and one where a check silently tested nothing. The
 * lesson generalises: a source audit is a hypothesis until something runs it.
 *
 * When runtime CONTRADICTS a claim, the discovery document is corrected first. No
 * architecture is written until the two agree.
 */
import { test, expect, Page } from "@playwright/test"

import { assertRunningBuild, WALK_PASSWORD } from "../support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

/** A brand-new account that has NOT been through onboarding — the real starting state. */
async function registerRaw(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Discovery Learner" }),
  })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  return (await auth.json()).access_token
}

async function profile(token: string) {
  const r = await fetch(`${API}/users/me`, { headers: { Authorization: `Bearer ${token}` } })
  return r.json()
}

/** Log in through the UI so the app's own routing decides where the learner lands. */
async function loginThroughUI(page: Page, email: string) {
  await page.goto("/login")
  await page.locator('input[type="email"]').fill(email)
  await page.locator('input[type="password"]').fill(WALK_PASSWORD)
  await page.locator('button[type="submit"]').click()
}

test("F1/F2 — answers given before the final button do not survive (audit claim)", async ({ page }, testInfo) => {
  test.setTimeout(120_000)
  const email = `onb-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  const before = await profile(token)
  expect(before.onboarding_completed, "a fresh account starts un-onboarded").toBeFalsy()
  expect(before.goal ?? null, "and with no goal").toBeFalsy()

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })

  // Past Lucy's intro, then answer ONLY the first question and abandon.
  const intro = page.getByRole("button", { name: /let's begin|skip the intro|explore first|go to dashboard/i }).first()
  if (await intro.count()) await intro.click()

  const firstGoal = page.getByRole("button", { name: /interview preparation/i }).first()
  await expect(firstGoal, "the goal question must be reachable").toBeVisible({ timeout: 30_000 })
  await firstGoal.click()

  // The learner leaves. This is the whole point: they made a decision.
  await page.goto("/dashboard")

  const after = await profile(token)
  expect(
    after.goal ?? null,
    "AUDIT CLAIM F1: a goal chosen before the final button is not persisted. " +
      "If this now FAILS, the product already saves per step and the discovery is wrong.",
  ).toBeFalsy()
})

test("F7 — an authenticated, half-onboarded learner can sit on /dashboard (audit claim)", async ({ page }, testInfo) => {
  test.setTimeout(120_000)
  const email = `onb-guard-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })

  // Walk away from onboarding without finishing it.
  await page.goto("/dashboard")
  await expect(
    page,
    "AUDIT CLAIM F7: nothing bounces a half-onboarded learner back. If this FAILS, a " +
      "guard exists that the source audit missed.",
  ).toHaveURL(/\/dashboard/, { timeout: 20_000 })

  expect((await profile(token)).onboarding_completed, "still un-onboarded").toBeFalsy()
})

test("F5/F6 — the profile hides the onboarding answers, and timeline defaults to 4 (audit claim)", async ({ page }, testInfo) => {
  test.setTimeout(150_000)
  const email = `onb-profile-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })

  const intro = page.getByRole("button", { name: /let's begin|skip the intro|explore first|go to dashboard/i }).first()
  if (await intro.count()) await intro.click()

  // Complete all three questions the way a learner does.
  await page.getByRole("button", { name: /interview preparation/i }).first().click()
  await page.getByRole("button", { name: /continue/i }).first().click()

  const track = page.locator("button").filter({ hasText: /python|javascript/i }).first()
  await expect(track, "the track question must offer a technology").toBeVisible({ timeout: 30_000 })
  await track.click()
  await page.getByRole("button", { name: /continue/i }).first().click()

  await page.getByRole("button", { name: /^fresher$/i }).first().click()
  await page.getByRole("button", { name: /continue|finish|done/i }).first().click()

  // The completion screen is the end of onboarding.
  await expect(page.getByRole("button", { name: /dashboard|start|begin/i }).first())
    .toBeVisible({ timeout: 60_000 })

  const saved = await profile(token)
  expect(saved.onboarding_completed, "onboarding is recorded as complete").toBeTruthy()
  expect(saved.goal, "the goal reached the server").toBe("interview_prep")
  expect(
    saved.target_timeline_weeks,
    "AUDIT CLAIM F6: a timeline nobody was asked for is submitted as 4. If this FAILS, " +
      "the default changed or the field is now asked.",
  ).toBe(4)

  // F5 — the profile page must not show goal/track/commitment anywhere.
  await page.goto("/profile")
  await expect(page.locator("body"), "the profile page must render").toBeVisible({ timeout: 30_000 })
  await page.waitForTimeout(2000)   // let the profile settle before reading its text
  const body = (await page.locator("body").innerText()).toLowerCase()
  for (const term of ["interview preparation", "learning goal", "weekly commitment"]) {
    expect(
      body.includes(term),
      `AUDIT CLAIM F5: the profile does not surface "${term}". If this FAILS, the profile ` +
        `already reads the onboarding answers back and the discovery is wrong.`,
    ).toBe(false)
  }
})
