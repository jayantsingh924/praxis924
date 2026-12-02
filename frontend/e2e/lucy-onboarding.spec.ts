/*
 * Praxis924 — Lucy Everywhere Sprint 1 walkthrough (entry journey).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Register → Lucy welcome (skippable) → scripted conversation (all six steps, with
 * acknowledgments) → PATCH CONTRACT FREEZE (payload keys must equal today's wizard's) →
 * completion → dashboard starting frame (knowledge-kinds honesty, no mastery claims).
 * Desktop + 375px; zero overflow; zero runtime errors. ADR 0023 compliance is asserted
 * where copy rules are testable (no "weak", honesty lines present).
 */
import { expect, test, type Page } from "@playwright/test"
import { attachRuntimeGuard } from "./support/learner"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const PASSWORD = "Walk#Through924"

// The wizard's PATCH contract as it ships today — S1 must not change it (S1-5).
const FROZEN_PATCH_KEYS = [
  "full_name", "experience_level", "target_role", "target_companies",
  "goal", "learning_track", "focus_areas", "target_timeline_weeks", "onboarding_completed",
].sort()

test.setTimeout(120_000)   // dev-server lazy compilation budget (prod serves prebuilt)

async function register(email: string): Promise<void> {
  await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: PASSWORD, full_name: "Entry Walk" }),
  })
}

async function login(page: Page, email: string): Promise<void> {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  const emailInput = page.locator('input[type="email"]')
  const passwordInput = page.locator('input[type="password"]')
  await emailInput.waitFor({ state: "visible" })
  for (let i = 0; i < 5; i++) {
    await emailInput.fill(email)
    await passwordInput.fill(PASSWORD)
    await page.waitForTimeout(300)
    if ((await emailInput.inputValue()) === email) break
  }
  await page.locator('button[type="submit"]').click()
  await page.waitForURL(/\/(dashboard|onboarding)/, { timeout: 20_000 })
}

async function assertNoHorizontalOverflow(page: Page, context: string): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, `horizontal overflow (${overflow}px) on ${context}`).toBeLessThanOrEqual(1)
}

test("lucy entry journey: welcome → conversation → contract freeze → starting frame", async ({ page }, testInfo) => {
  const email = `lucy-entry-${testInfo.project.name}-${Date.now()}@example.com`
  await register(email)
  const guard = attachRuntimeGuard(page)
  await login(page, email)

  // Fresh learner lands on onboarding — Lucy's welcome beat first (Article V honesty).
  await page.goto("/onboarding")
  await expect(page.getByText("Hi — I'm Lucy.")).toBeVisible()
  await expect(page.getByText(/I don't know you yet/)).toBeVisible()
  await assertNoHorizontalOverflow(page, "welcome beat")
  await page.getByRole("button", { name: /let's set up together/i }).click()

  // Step 1 — goal, with Lucy's acknowledgment on selection.
  await expect(page.getByText("So — what brings you here?")).toBeVisible()
  await page.getByRole("button", { name: /interview preparation/i }).click()
  await expect(page.getByText(/evidence matters double/i)).toBeVisible()
  await page.getByRole("button", { name: /^continue$/i }).click()

  // Step 2 — name + experience.
  await expect(page.getByText("Tell me a little about you.")).toBeVisible()
  await page.locator('input[placeholder*="Alex"]').fill("Entry Walk")
  await page.getByRole("button", { name: /^fresher$/i }).click()
  await expect(page.getByText(/zero bad habits/i)).toBeVisible()
  await page.getByRole("button", { name: /^continue$/i }).click()

  // Step 3 — track (pick the first technology card).
  await expect(page.getByText("Which track should we build around?")).toBeVisible()
  const trackCard = page.locator("button:has(svg)").filter({ hasText: /python|javascript|\.net/i }).first()
  await trackCard.click()
  await expect(page.getByText(/locked in/i)).toBeVisible()
  await page.getByRole("button", { name: /^continue$/i }).click()

  // Step 4 — focus.
  await expect(page.getByText("What matters most to you right now?")).toBeVisible()
  await page.getByRole("button", { name: /data structures/i }).click()
  await expect(page.getByText(/one clear priority/i)).toBeVisible()
  await page.getByRole("button", { name: /^continue$/i }).click()

  // Step 5 — timeline (default 4 weeks is preselected; Lucy still acknowledges).
  await expect(page.getByText("How much runway do we have?")).toBeVisible()
  await expect(page.getByText(/balanced/i).first()).toBeVisible()
  await page.getByRole("button", { name: /^continue$/i }).click()

  // Step 6 — review, then finish with the PATCH contract frozen.
  await expect(page.getByText("Here's what I heard.")).toBeVisible()
  const patchPromise = page.waitForRequest(
    (r) => r.url().includes("/users/me") && r.method() === "PATCH", { timeout: 20_000 },
  )
  await page.getByRole("button", { name: /complete setup/i }).click()
  const patch = await patchPromise
  const payloadKeys = Object.keys(patch.postDataJSON() ?? {}).sort()
  expect(payloadKeys, "onboarding PATCH contract must not change (S1-5)").toEqual(FROZEN_PATCH_KEYS)

  // Completion — Lucy's honest close, then the dashboard starting frame.
  await expect(page.getByText("Setup done. Now the real part begins.")).toBeVisible({ timeout: 20_000 })
  await page.getByRole("button", { name: /start learning/i }).click()
  await page.waitForURL(/\/dashboard/)

  // S1-4: knowledge kinds separated; navigation CTA present; zero mastery claims.
  // (30s: dev-server may lazily compile /dashboard on first hit + presence fetch after hydration)
  await expect(page.getByText(/What I don't know yet is you/i)).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/from your first answer on, I'm learning/i)).toBeVisible()
  await expect(page.getByRole("button", { name: /start learning|browse the curriculum/i }).first()).toBeVisible()
  await expect(page.locator("body")).not.toContainText("You are weak")
  await assertNoHorizontalOverflow(page, "dashboard starting frame")

  guard.assertNoPageErrors("lucy entry journey")
})
