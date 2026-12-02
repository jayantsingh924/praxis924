/*
 * Praxis924 — PRODUCTION acceptance walkthrough (Gate LX closure evidence).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Runs against the LIVE site — read-mostly by design: the only writes are one clearly-labeled
 * walkthrough learner account per project (lx-walkthrough-*@praxis924.test) exercising the real
 * register → onboarding → learn flow. Skipped entirely unless PLAYWRIGHT_BASE_URL points at an
 * https origin, so `npx playwright test` against local dev never runs it by accident.
 *
 *   PLAYWRIGHT_BASE_URL=https://praxis924.com npx playwright test e2e/prod-acceptance.spec.ts
 *
 * Verifies the canonical hierarchy Technology ▸ Domain ▸ Framework ▸ Path ▸ Lesson on every
 * learner surface after the 2026-07-26 hierarchy migration (FastAPI, React, ASP.NET Core).
 * Navigation is href-assert + goto (not click) on purpose: the assertion is "the UI exposes the
 * canonical URL and that URL renders", which is immune to click-vs-hydration timing flake.
 */
import { test, expect, type Page } from "@playwright/test"
import { attachRuntimeGuard } from "./support/learner"

const PROD = (process.env.PLAYWRIGHT_BASE_URL ?? "").startsWith("https://")
test.skip(!PROD, "prod acceptance runs only with an https PLAYWRIGHT_BASE_URL")

const WALK_PASSWORD = "Lx#Walk2026!prod"

/** Assert a link with this exact href is present in the DOM, then navigate to it.
 * goto retries once: the App Router can abort a document navigation that races an
 * in-flight Link prefetch for the same URL (net::ERR_ABORTED) — transient, not a defect. */
async function followHref(page: Page, href: string) {
  await expect(page.locator(`a[href="${href}"]`).first()).toBeVisible({ timeout: 15_000 })
  try {
    await page.goto(href)
  } catch {
    await page.waitForTimeout(500)
    await page.goto(href)
  }
}

test.describe("prod acceptance — canonical hierarchy on every learner surface", () => {
  // Real-internet round-trips + a full onboarding flow: the local 30s default is too tight.
  test.beforeEach(() => test.setTimeout(120_000))

  test("guest browse: Python ▸ Web Development ▸ FastAPI ▸ path ▸ lesson", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await page.goto("/learn/python")
    // Tree view: FastAPI is a card INSIDE the Web Development section, never a sibling area.
    await expect(page.getByRole("heading", { name: "Web Development" })).toBeVisible({ timeout: 15_000 })
    await followHref(page, "/learn/python/web-development/fastapi")
    // Leaf: its learning paths.
    await followHref(page, "/learn/python/web-development/fastapi/getting-started-with-fastapi")
    // Path view: breadcrumb carries the chain; ordered lesson list present.
    await expect(page.getByText("Web Development").first()).toBeVisible()
    const firstLesson = page.locator('ol a[href^="/learn/lessons/"]').first()
    await expect(firstLesson).toBeVisible()
    const lessonHref = await firstLesson.getAttribute("href")
    await page.goto(lessonHref!)
    await page.waitForLoadState("networkidle")
    guard.assertNoPageErrors("python browse chain")
  })

  test("guest browse: JavaScript ▸ Frontend Development ▸ React", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await page.goto("/learn/javascript")
    await expect(page.getByRole("heading", { name: "Frontend Development" })).toBeVisible({ timeout: 15_000 })
    await followHref(page, "/learn/javascript/frontend-development/react")
    await expect(page.locator('a[href*="/react/"]').first()).toBeVisible()
    guard.assertNoPageErrors("react browse chain")
  })

  test("guest browse: .NET ▸ Web Development ▸ ASP.NET Core", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await page.goto("/learn/dotnet")
    await expect(page.getByRole("heading", { name: "Web Development" })).toBeVisible({ timeout: 15_000 })
    await followHref(page, "/learn/dotnet/web-development/aspnet-core")
    await expect(page.locator('a[href*="/aspnet-core/"]').first()).toBeVisible()
    guard.assertNoPageErrors("aspnet browse chain")
  })

  test("search results carry the full ancestry chain", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await page.goto("/search")
    const box = page.getByPlaceholder(/Python decorators/)
    await expect(box).toBeVisible({ timeout: 15_000 })
    // Hydration-revert-safe: a fill() landing before React hydrates is silently reverted
    // (bit the desktop run — mobile was slow enough to hydrate first).
    for (let attempt = 0; attempt < 5; attempt++) {
      await box.fill("fastapi")
      await page.waitForTimeout(400)
      if ((await box.inputValue()) === "fastapi") break
    }
    // Debounced server search; the joined ancestry line proves the FULL chain reaches the UI.
    await expect(page.getByText(/Web Development ▸ FastAPI ▸/).first())
      .toBeVisible({ timeout: 20_000 })
    guard.assertNoPageErrors("search")
  })

  test("legacy technology route redirects into the canonical browse", async ({ page }) => {
    await page.goto("/learn/technologies/python")
    await expect(page).toHaveURL(/\/learn\/python$/, { timeout: 15_000 })
  })

  test("new learner: register → onboarding → dashboard → lesson → surfaces", async ({ page }, testInfo) => {
    const guard = attachRuntimeGuard(page)
    // One identifiable account per project run; re-runs reuse it via the login fallback.
    // NOT .test — the backend email validator rejects special-use/reserved TLDs.
    const email = `lx-walkthrough-${testInfo.project.name}@praxis924.com`

    await page.goto("/register")
    await page.waitForLoadState("networkidle")
    // Hydration-revert-safe fill (support/learner.ts pattern).
    for (let attempt = 0; attempt < 5; attempt++) {
      await page.locator("#full_name").fill(`LX Walkthrough ${testInfo.project.name}`)
      await page.locator("#email").fill(email)
      await page.locator("#password").fill(WALK_PASSWORD)
      await page.waitForTimeout(300)
      if ((await page.locator("#email").inputValue()) === email) break
    }
    await page.locator('button[type="submit"]').click()
    const registered = await page
      .waitForURL(/\/(onboarding|dashboard)/, { timeout: 20_000 })
      .then(() => true)
      .catch(() => false)
    if (!registered) {
      // Account exists from a prior run — sign in instead.
      await page.goto("/login")
      await page.waitForLoadState("networkidle")
      for (let attempt = 0; attempt < 5; attempt++) {
        await page.locator('input[type="email"]').fill(email)
        await page.locator('input[type="password"]').fill(WALK_PASSWORD)
        await page.waitForTimeout(300)
        if ((await page.locator('input[type="email"]').inputValue()) === email) break
      }
      await page.locator('button[type="submit"]').click()
      await page.waitForURL(/\/(dashboard|onboarding)/, { timeout: 20_000 })
    }

    if (page.url().includes("/onboarding")) {
      await page.getByRole("button", { name: /Skill Enhancement/ }).click()
      await page.getByRole("button", { name: /Continue/ }).click()
      await page.getByRole("button", { name: "Fresher", exact: true }).click()
      await page.getByRole("button", { name: /Continue/ }).click()
      await page.getByRole("button", { name: /Python/ }).first().click()
      await page.getByRole("button", { name: /Continue/ }).click()
      await page.getByRole("button", { name: /Core Concepts|Hands-on Projects|Best Practices|Advanced Topics/ }).first().click()
      await page.getByRole("button", { name: /Continue/ }).click()
      await page.getByRole("button", { name: /Continue/ }).click()
      await page.getByRole("button", { name: /Complete Setup/ }).click()
      await expect(page.getByText("You're all set!")).toBeVisible({ timeout: 30_000 })
    }

    // Dashboard renders for the signed-in learner.
    await page.goto("/dashboard")
    await page.waitForLoadState("networkidle")

    // Lesson viewer through the canonical chain, signed in.
    await page.goto("/learn/python/web-development/fastapi/getting-started-with-fastapi")
    const firstLesson = page.locator('ol a[href^="/learn/lessons/"]').first()
    await expect(firstLesson).toBeVisible({ timeout: 15_000 })
    const lessonHref = await firstLesson.getAttribute("href")
    await page.goto(lessonHref!)
    await page.waitForLoadState("networkidle")

    // Roadmap, notifications bell area, progress all open without runtime breakage.
    await page.goto("/roadmap")
    await page.waitForLoadState("networkidle")
    await page.goto("/progress")
    await page.waitForLoadState("networkidle")
    guard.assertNoPageErrors("authenticated surfaces")
  })
})
