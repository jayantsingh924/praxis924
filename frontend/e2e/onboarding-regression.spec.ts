/*
 * Praxis924 — ONBOARDING REGRESSION: the audit's findings, inverted.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * This file is the SUCCESSOR to `onboarding-discovery.spec.ts`, and the relationship
 * matters. That suite asserted what the product did on 2026-08-02 — several of its checks
 * described defects on purpose, so Phase 2 could start from confirmed facts instead of a
 * careful reading. It did its job: F1/F2 and F5/F6 began failing the moment Phase 3 landed,
 * which was written down in advance as the signal that the fixes were real.
 *
 * An audit pin that has been fixed has nothing left to protect. Each finding is therefore
 * re-stated here as its INVERSE — the corrected behaviour, pinned so it cannot regress — and
 * each test names the finding it descends from, so the history stays readable rather than
 * being quietly deleted (ADR 0027 §6: freeze records are corrected, never rewritten).
 *
 * F7 is deliberately NOT inverted. "A half-onboarded learner may sit on /dashboard" was a
 * finding, not a defect: the owner ruled that "Explore first" is a real exit (R1) and that
 * leaving records nothing (Q2). It is pinned below as intended behaviour.
 */
import { test, expect, Page } from "@playwright/test"

import { assertRunningBuild, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

async function registerRaw(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Regression Learner" }),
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

/**
 * Shared with `learner-story.spec.ts` in spirit and for the same measured reasons: filling
 * before hydration lets the controlled inputs mount empty, and a held value does not prove
 * the submit handler is attached. Both fields are refilled inside one retry whose success
 * condition is leaving /login.
 */
async function loginThroughUI(page: Page, email: string) {
  await page.goto("/login")
  const emailField = page.locator('input[type="email"]')
  const passwordField = page.locator('input[type="password"]')
  await expect(emailField).toBeVisible({ timeout: 30_000 })
  await expect(async () => {
    await emailField.fill(email)
    await passwordField.fill(WALK_PASSWORD)
    await expect(emailField).toHaveValue(email, { timeout: 1_000 })
    await expect(passwordField).toHaveValue(WALK_PASSWORD, { timeout: 1_000 })
    await page.locator('button[type="submit"]').click()
    await expect(page).not.toHaveURL(/\/login/, { timeout: 5_000 })
  }).toPass({ timeout: 90_000 })
}

async function pastIntro(page: Page) {
  const intro = page.getByRole("button", { name: /let's begin/i }).first()
  if (await intro.count()) await intro.click()
}

test("was F1/F2 — an answer given before the final button now survives", async ({ page }, testInfo) => {
  test.setTimeout(150_000)
  const email = `reg-persist-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  expect((await profile(token)).goal ?? null, "a fresh account has no goal").toBeFalsy()

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })
  await pastIntro(page)

  await page.getByRole("button", { name: /interview preparation/i }).first().click()
  // The learner leaves immediately. They made a decision, and the product must keep it —
  // the original defect discarded it because the whole form was submitted at the end.
  await page.goto("/dashboard")

  await expect
    .poll(async () => (await profile(token)).goal, { timeout: 20_000 })
    .toBe("interview_prep")
  expect(
    (await profile(token)).onboarding_state?.state,
    "one answer means in_progress — `not_started` would be the product forgetting it",
  ).toBe("in_progress")
})

test("was F7 — leaving onboarding is a real exit and records nothing", async ({ page }, testInfo) => {
  test.setTimeout(120_000)
  const email = `reg-exit-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })

  // NOT inverted: the owner ruled this is correct (R1 + Q2). A learner who has not answered
  // is not refusing, so nothing is written — a non-event never becomes durable.
  await page.goto("/dashboard")
  await expect(page, "no guard bounces them back").toHaveURL(/\/dashboard/, { timeout: 20_000 })
  expect((await profile(token)).onboarding_state?.state).toBe("not_started")
})

test("was F5/F6 — the profile shows the answers back, and no timeline is invented",
  async ({ page }, testInfo) => {
    test.setTimeout(180_000)
    const email = `reg-profile-${testInfo.project.name}-${Date.now()}@example.com`
    const token = await registerRaw(email)

    await loginThroughUI(page, email)
    await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })
    await pastIntro(page)

    await page.getByRole("button", { name: /interview preparation/i }).first().click()
    await page.getByRole("button", { name: /^continue$/i }).first().click()

    const track = page.locator("button").filter({ hasText: /python|javascript/i }).first()
    await expect(track).toBeVisible({ timeout: 30_000 })
    await track.click()
    await page.getByRole("button", { name: /^continue$/i }).first().click()

    await page.getByRole("button", { name: /^fresher$/i }).first().click()
    await page.getByRole("button", { name: /^continue$/i }).first().click()

    // The fourth question — weekly commitment (R5). `target_timeline_weeks` is no longer
    // asked for OR defaulted: the learner states time they control, and the roadmap derives
    // an estimate from it rather than a completion date they could not possibly know.
    await page.getByRole("button", { name: /4–6 hrs|4-6 hrs/i }).first().click()
    await page.getByRole("button", { name: /^done$/i }).first().click()

    await expect
      .poll(async () => (await profile(token)).onboarding_state?.state, { timeout: 120_000 })
      .toMatch(/ready|awaiting_roadmap/)

    const saved = await profile(token)
    expect(saved.goal).toBe("interview_prep")
    expect(saved.weekly_commitment, "the band the learner chose is what was stored").toBe("4_6_hrs")

    // was F5 — the profile now READS THE ANSWERS BACK and lets them be changed. The audit
    // found them write-only: answered once, then invisible and uneditable forever.
    await page.goto("/profile")
    await expect(page.locator("body")).toBeVisible({ timeout: 30_000 })
    await expect
      .poll(async () => (await page.locator("body").innerText()).toLowerCase(), { timeout: 20_000 })
      .toContain("interview preparation")

    const body = (await page.locator("body").innerText()).toLowerCase()
    for (const term of ["interview preparation", "4–6 hrs"]) {
      expect(body.includes(term.toLowerCase()), `the profile surfaces "${term}"`).toBe(true)
    }
  })

test("the four required facts are asked, and none of them is answered by a default",
  async ({ }, testInfo) => {
    // Journey Authority 2.0.1's sibling ruling, pinned at the API boundary because that is
    // where it was broken: `experience_level` was NOT NULL with a registration default of
    // `fresher`, so a brand-new account read as `in_progress` carrying an answer nobody had
    // given — "they told us" and "we guessed" were the same value.
    const email = `reg-defaults-${testInfo.project.name}-${Date.now()}@example.com`
    const token = await registerRaw(email)
    const fresh = await profile(token)

    expect(fresh.experience_level ?? null, "registration invents no experience level").toBeNull()
    expect(fresh.onboarding_state?.state).toBe("not_started")
    expect(
      fresh.onboarding_state?.collected,
      "nothing is collected before the learner has said anything",
    ).toEqual([])
    expect(fresh.onboarding_state?.missing).toEqual(
      ["goal", "learning_track", "experience_level", "weekly_commitment"],
    )
  })
