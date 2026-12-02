/*
 * Praxis924 — Topic Practice browser walkthrough (PR #31 pre-merge quality gate).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Drives the REAL app (desktop + 375px iPhone SE) through the first Practice Engine V2
 * surface: register → login → /practice index (exploratory framing, "why" panel) →
 * topic detail (S4 list) → workspace deep-link preselect. Asserts the Recommendation
 * Policy's copy rules render (never "weak" for a fresh learner), no horizontal overflow
 * at 375px, and zero uncaught runtime errors.
 */
import { expect, test, type Page } from "@playwright/test"
import { attachRuntimeGuard } from "./support/learner"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const PASSWORD = "Walk#Through924"

async function registerOnboardedLearner(email: string): Promise<void> {
  await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: PASSWORD, full_name: "TP Browser Walk" }),
  })
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: PASSWORD }),
  })
  if (!auth.ok) throw new Error(`walkthrough learner auth failed: ${auth.status}`)
  const token = (await auth.json()).access_token
  // Skip the onboarding gate so login lands on /dashboard.
  await fetch(`${API}/users/me`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({
      goal: "walkthrough", learning_track: "python", focus_areas: "walkthrough",
      onboarding_completed: true,
    }),
  })
}

async function login(page: Page, email: string): Promise<void> {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  const emailInput = page.locator('input[type="email"]')
  const passwordInput = page.locator('input[type="password"]')
  await emailInput.waitFor({ state: "visible" })
  let filled = false
  for (let attempt = 0; attempt < 5 && !filled; attempt++) {
    await emailInput.fill(email)
    await passwordInput.fill(PASSWORD)
    await page.waitForTimeout(300)
    filled =
      (await emailInput.inputValue()) === email &&
      (await passwordInput.inputValue()) === PASSWORD
  }
  await page.locator('button[type="submit"]').click()
  await page.waitForURL(/\/dashboard/, { timeout: 15_000 })
}

/** CLAUDE.md's cardinal mobile sin: the page body must never scroll horizontally. */
async function assertNoHorizontalOverflow(page: Page, context: string): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, `horizontal overflow (${overflow}px) on ${context}`).toBeLessThanOrEqual(1)
}

// Dev-server first-hit compilation (this flow crosses four lazy-compiled routes, one of
// them the Monaco workspace) can exceed the default 30s budget. Production serves a
// prebuilt bundle — this is harness latency, not app slowness.
test.setTimeout(120_000)

test("topic practice: index → topic → workspace preselect", async ({ page }, testInfo) => {
  // NOT @praxis924.test — the API's EmailStr rejects special-use TLDs (.test); the seeded
  // walk-* learners bypass that by being provisioned directly in the DB.
  const email = `tp-browser-${testInfo.project.name}-${Date.now()}@example.com`
  await registerOnboardedLearner(email)
  const guard = attachRuntimeGuard(page)
  await login(page, email)

  // 1. Index — exploratory framing for a fresh learner (D-1/E3), never "weak".
  await page.goto("/practice")
  await expect(page.getByRole("heading", { name: "Practice by topic" })).toBeVisible()
  await expect(page.getByText("Explore these topics to start building evidence.")).toBeVisible()
  const firstCard = page.getByText("Not explored yet", { exact: false }).first()
  await expect(firstCard).toBeVisible()
  await expect(page.locator("body")).not.toContainText("You are weak")
  await assertNoHorizontalOverflow(page, "/practice index")

  // 2. Explainability (E1): the "why" panel renders the NO_EVIDENCE sentence from codes.
  await page.getByRole("button", { name: /why am i seeing this/i }).first().click()
  await expect(page.getByText("You haven't attempted anything on this skill yet.")).toBeVisible()

  // 3. Topic detail — S4 list with at least one challenge row.
  await page.getByRole("link", { name: /practice this topic/i }).first().click()
  await page.waitForURL(/\/practice\/topics\//)
  await expect(page.getByRole("link", { name: /all topics/i })).toBeVisible()
  const challengeRow = page.locator('a[href*="?challenge="]').first()
  await expect(challengeRow).toBeVisible()
  await assertNoHorizontalOverflow(page, "topic detail")

  // 4. Workspace deep-link: lands on the Challenge tab with the problem preselected.
  const href = await challengeRow.getAttribute("href")
  await challengeRow.click()
  await page.waitForURL(/\/practice\/[0-9a-f-]+\?challenge=/, { timeout: 15_000 })
  expect(page.url()).toContain(href!.split("?")[1])
  // The dev DB's one generated challenge — served from the DB, no LLM call.
  await expect(page.getByText("Basic Task Model").first()).toBeVisible({ timeout: 15_000 })
  await assertNoHorizontalOverflow(page, "workspace deep-link")

  guard.assertNoPageErrors("topic practice walkthrough")
})
