/*
 * Praxis924 — Lucy Everywhere Sprint 2 walkthrough: the learning loop.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Fresh learner → lesson INTRO (new-ground honesty, past/current/future arc) →
 * complete via API → OUTRO (explained choices) → workspace VERDICT frame
 * (What→Why→Next) with the grade API route-mocked — the judge is never called,
 * mirroring Article III's no-second-evaluation rule at the harness level too.
 * Desktop + 375px; overflow + runtime guards.
 *
 * Uses the dev DB's stable fixtures: the skill-tagged lesson "Request Bodies with
 * Pydantic" and its generated challenge "Basic Task Model".
 */
import { expect, test, type Page } from "@playwright/test"
import { attachRuntimeGuard, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const LESSON = "d61ea66a-f3c9-42d4-9c15-0c7159e44e20"      // request-bodies-with-pydantic (input-modeling)
const CHALLENGE = "11b03ace-6391-40e8-9139-9a4ab93b84ee"   // Basic Task Model (generated)

test.setTimeout(180_000)

// The PWA service worker takes over fetches after its first activation (the mid-test reload
// hands it control), and SW-mediated requests BYPASS page.route — the grade mock silently
// stops intercepting. Block SWs here: this spec's contract is "the judge is never called".
test.use({ serviceWorkers: "block" })

async function makeLearner(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "S2 Walk" }),
  })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  if (!auth.ok) throw new Error(`token failed: ${auth.status}`)
  const token = (await auth.json()).access_token
  const patch = await fetch(`${API}/users/me`, {
    method: "PATCH", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ goal: "w", learning_track: "python", focus_areas: "w", onboarding_completed: true }),
  })
  if (!patch.ok) throw new Error(`onboarding patch failed: ${patch.status}`)
  return token
}

async function assertNoHorizontalOverflow(page: Page, context: string): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, `horizontal overflow (${overflow}px) on ${context}`).toBeLessThanOrEqual(1)
}

test("lucy learning loop: intro → outro → verdict frame", async ({ page }, testInfo) => {
  const email = `lucy-s2-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const guard = attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  // 1. INTRO — fresh learner: new-ground honesty + the future beat (S2-6).
  await page.goto(`/learn/lessons/${LESSON}`)
  // Lesson content first (dev-server lazy compile makes the first paint slow), then Lucy.
  await expect(
    page.getByRole("heading", { name: "Request Bodies with Pydantic" }).first(),
  ).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText("before you start")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/new ground for you/i)).toBeVisible()
  await expect(page.getByText(/one step closer|closes the loop/i)).toBeVisible()
  await expect(page.locator("body")).not.toContainText("You are weak")
  await assertNoHorizontalOverflow(page, "lesson intro")

  // 2. OUTRO — complete via the real API, reload, choices appear (S2-7).
  const done = await fetch(`${API}/progress/lessons/${LESSON}/complete`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ completed: true }),
  })
  if (!done.ok) throw new Error(`complete failed: ${done.status}`)
  await page.reload()
  await expect(
    page.getByRole("heading", { name: "Request Bodies with Pydantic" }).first(),
  ).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText("lesson complete")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/where next is your call/i)).toBeVisible()
  await expect(page.getByText(/strongest evidence you can give me/i)).toBeVisible()   // challenge choice
  await assertNoHorizontalOverflow(page, "lesson outro")

  // 3. VERDICT frame — grade route MOCKED (the judge is never called from e2e).
  let gradeMockHits = 0
  page.on("request", (r) => { if (r.url().endsWith("/grade")) console.log("[grade-req]", r.url()) })
  await page.route("**/grade", (route) => {
    gradeMockHits++
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        passed: true, feedback: "Mocked verdict for the frame test.",
        scores: { correctness: 95, complexity: 90, style: 92 }, solved: true,
      }),
    })
  })
  await page.goto(`/practice/${LESSON}?challenge=${CHALLENGE}`)
  const submitBtn = page.getByRole("button", { name: /^submit$/i })
  await expect(submitBtn).toBeEnabled({ timeout: 60_000 })
  await submitBtn.click()
  // Mobile stacks the workspace into Problem|Code pane tabs; the result panel lives in Code.
  const codePane = page.getByRole("button", { name: /^code$/i })
  if (await codePane.isVisible().catch(() => false)) await codePane.click()
  // WHAT (judge card) → WHY (Lucy's evidence meaning) → NEXT (composed action).
  await expect(page.getByText(/accepted/i)).toBeVisible({ timeout: 15_000 })
  expect(gradeMockHits, "the judge must never be called from e2e — grade was mocked").toBeGreaterThan(0)
  await expect(page.getByText(/code evidence toward Input Modeling/i)).toBeVisible()
  await expect(page.getByText(/while it's fresh|nearly done|carry this/i)).toBeVisible()
  await assertNoHorizontalOverflow(page, "verdict frame")

  guard.assertNoPageErrors("lucy learning loop")
})
