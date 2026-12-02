/*
 * Praxis924 — Lucy Everywhere Sprint 4 walkthrough: continuous presence.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * "Lucy should feel continuously present." An EVIDENCE learner (real attempts + a real
 * lesson completion through the real API) sees: the mentor timeline narrating recorded
 * history, the compact mentor card following them across learn/practice/progress with
 * surface-shaped framing, and the navigation badge pulling them back to today's plan.
 * A FRESH learner sees none of it fabricated: empty timeline, honest warming-up card,
 * no badge (Article V). Desktop + 375px; overflow + runtime guards; SWs blocked.
 *
 * Dev-DB fixtures: same tagged lesson + exercises as lucy-dashboard.spec.ts.
 */
import { expect, test } from "@playwright/test"
import { attachRuntimeGuard, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const LESSON = "d61ea66a-f3c9-42d4-9c15-0c7159e44e20"
const EXERCISES = [
  "a1e0adf5-4fab-4b21-a285-cbbef8e58437",
  "9287dcc4-7d1f-4f36-94f4-2b99a27c4fd1",
  "5b991a02-db69-4fdf-82a5-10c225f8e01d",
  "34a5e7a9-e500-4f65-8104-1dd035226a82",
]

test.setTimeout(180_000)
test.use({ serviceWorkers: "block" })

async function makeLearner(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "S4 Walk" }),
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

async function assertNoHorizontalOverflow(page: import("@playwright/test").Page, context: string) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, `horizontal overflow (${overflow}px) on ${context}`).toBeLessThanOrEqual(1)
}

test("evidence learner: timeline, compact card, and nav badge follow them", async ({ page }, testInfo) => {
  const email = `lucy-s4-work-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)

  // Real history through the real API, BEFORE the first dashboard visit (INV-36):
  // four correct answers + one lesson completion — the recorded facts the timeline shows.
  for (const ex of EXERCISES) {
    const r = await fetch(`${API}/progress/exercises/${ex}/attempt`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ is_correct: true, answer: "e2e", lesson_id: LESSON }),
    })
    if (!r.ok) throw new Error(`attempt failed: ${r.status}`)
  }
  const done = await fetch(`${API}/progress/lessons/${LESSON}/complete`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ completed: true }),
  })
  if (!done.ok) throw new Error(`complete failed: ${done.status}`)

  const guard = attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  // Dashboard: the recent timeline slice narrates the recorded completion…
  await expect(page.getByTestId("lucy-timeline")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/Completed .*Request Bodies with Pydantic/)).toBeVisible()
  // …and the nav anchor carries the live pull back to the plan (desktop sidebar).
  if (testInfo.project.name === "desktop") {
    await expect(page.getByTestId("lucy-nav-badge")).toBeVisible()
  }
  await assertNoHorizontalOverflow(page, "dashboard")

  // Learn: the compact card follows, in learn framing.
  await page.goto("/learn")
  await expect(page.getByTestId("lucy-compact-card")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText("You're working on Python.")).toBeVisible()
  await assertNoHorizontalOverflow(page, "learn")

  // Practice: same thread, evidence framing.
  await page.goto("/practice")
  await expect(page.getByTestId("lucy-compact-card")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/Evidence time/)).toBeVisible()
  await assertNoHorizontalOverflow(page, "practice")

  // Progress: interpretation framing + the full journey.
  await page.goto("/progress")
  await expect(page.getByTestId("lucy-compact-card")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText("Your journey with Lucy")).toBeVisible()
  await assertNoHorizontalOverflow(page, "progress")

  guard.assertNoPageErrors("continuous presence")
})

test("fresh learner: nothing is fabricated", async ({ page }, testInfo) => {
  const email = `lucy-s4-fresh-${testInfo.project.name}-${Date.now()}@example.com`
  await makeLearner(email)
  const guard = attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  // No recorded history ⇒ no timeline section at all, and no badge pull.
  await expect(page.getByText("getting to know you")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId("lucy-timeline")).toHaveCount(0)
  await expect(page.getByTestId("lucy-nav-badge")).toHaveCount(0)

  // The compact card stays honest on learn — presence without pretence.
  await page.goto("/learn")
  await expect(page.getByTestId("lucy-compact-card")).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText("Still getting to know you — every answer teaches me more.")).toBeVisible()
  await expect(page.getByText(/focus items? today/)).toHaveCount(0)
  await assertNoHorizontalOverflow(page, "fresh learn")

  guard.assertNoPageErrors("fresh continuity")
})
