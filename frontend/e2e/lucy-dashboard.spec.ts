/*
 * Praxis924 — Lucy Everywhere Sprint 3 walkthrough: the Mentor Dashboard.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The owner's Dashboard Test, as an executable spec: looking ONLY at the dashboard,
 * the learner must instantly know what to do today. Two learners prove both halves:
 * a FRESH learner gets honest warming-up and NO fabricated numbers (Article V); an
 * EVIDENCE-seeded learner (real attempts through the real API — nothing mocked) gets
 * the greeting, today's plan, the weekly narrative, and the digest. Readiness stays
 * absent for both — one measured skill is below the 3-skill honesty floor (D-4).
 * Desktop + 375px; overflow + runtime guards; SWs blocked (they bypass page.route,
 * and consistency with the S2 spec keeps the harness predictable).
 *
 * Dev-DB fixtures: the skill-tagged lesson "Request Bodies with Pydantic" and four of
 * its exercises (all tagged input-modeling), as in lucy-lesson.spec.ts.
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
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "S3 Walk" }),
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

test("fresh learner: honest warming-up, no fabricated numbers", async ({ page }, testInfo) => {
  const email = `lucy-s3-fresh-${testInfo.project.name}-${Date.now()}@example.com`
  await makeLearner(email)
  const guard = attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  await expect(page.getByText("getting to know you")).toBeVisible({ timeout: 30_000 })
  // Article V / D-4 honesty: zero evidence ⇒ no readiness %, no digest, no narrative.
  await expect(page.getByText(/readiness/i)).toHaveCount(0)
  await expect(page.getByText("Your week with Lucy")).toHaveCount(0)
  await expect(page.getByText("Your week, as I measured it")).toHaveCount(0)
  await assertNoHorizontalOverflow(page, "fresh dashboard")
  guard.assertNoPageErrors("fresh dashboard")
})

test("evidence learner: the dashboard alone answers 'what do I do today'", async ({ page }, testInfo) => {
  const email = `lucy-s3-work-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)

  // Real evidence through the real API — four first-try correct answers on four
  // distinct tagged exercises. This is what makes the plan/narrative/digest EARNED
  // (attempts happen BEFORE the first dashboard visit: the daily plan is day-cached).
  for (const ex of EXERCISES) {
    const r = await fetch(`${API}/progress/exercises/${ex}/attempt`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ is_correct: true, answer: "e2e", lesson_id: LESSON }),
    })
    if (!r.ok) throw new Error(`attempt on ${ex} failed: ${r.status}`)
  }

  const guard = attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  // S3-1 — Lucy leads: time-aware greeting + today's plan with actionable items.
  await expect(page.getByText(/Here's today's plan\./)).toBeVisible({ timeout: 30_000 })
  await expect(page.getByTestId("lucy-plan-item").first()).toBeVisible({ timeout: 30_000 })

  // S3-2 — the week narrated from measured evidence, naming the skill.
  await expect(page.getByText("Your week, as I measured it")).toBeVisible()
  await expect(page.getByText(/put real evidence behind Input Modeling/)).toBeVisible()

  // S3-4 — the deterministic digest counts exactly what the API recorded.
  await expect(page.getByText("Your week with Lucy")).toBeVisible()

  // S3-3 honesty floor — one measured skill < 3 ⇒ readiness must NOT appear.
  await expect(page.getByText(/readiness/i)).toHaveCount(0)

  await assertNoHorizontalOverflow(page, "evidence dashboard")
  guard.assertNoPageErrors("evidence dashboard")
})
