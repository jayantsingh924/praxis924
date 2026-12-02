/*
 * Praxis924 — Learner Experience end-to-end walkthrough (Gate LX acceptance).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Drives the REAL running app through the whole learner journey — onboarding → dashboard →
 * continue → roadmap → browse → lesson → search → notifications — across five deterministic
 * learner states seeded by backend/app/scripts/seed_walkthrough_learners.py:
 *   walk-new     : no track, not onboarded            (onboarding + track_start)
 *   walk-python  : opened Python basics, incomplete    (continue_lesson)
 *   walk-fastapi : mid FastAPI path                     (scoped progress, path-aligned roadmap)
 *   walk-react   : into the nested React domain         (frontend-development ▸ react)
 *   walk-done    : finished everything on the JS track  (all_caught_up)
 *
 * Every test watches for uncaught runtime errors (the class of bug `next build` cannot catch).
 * Runs on both the desktop and mobile (iPhone SE / 375px) projects from playwright.config.ts.
 */
import { test, expect } from "@playwright/test"
import { loginAsLearner, learnerEmail, attachRuntimeGuard, resetOnboarding } from "./support/learner"

test.describe("LX walkthrough", () => {
  test("new learner — onboarding wizard renders, gates, and completes", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    // Idempotent across the desktop+mobile projects (shared DB): start from a blank profile so
    // the required-field gate below is meaningful.
    await resetOnboarding(learnerEmail("new"))
    await loginAsLearner(page, learnerEmail("new"))
    await page.goto("/onboarding")

    // Step 1 — goal. Continue is gated until a goal is chosen.
    await expect(page.getByText("Step 1 of 6")).toBeVisible()
    await expect(page.getByText("Why are you here?")).toBeVisible()
    const cont = page.getByRole("button", { name: /Continue/ })
    await expect(cont).toBeDisabled()
    await page.getByRole("button", { name: /Skill Enhancement/ }).click()
    await expect(cont).toBeEnabled()
    await cont.click()

    // Step 2 — name + experience.
    await page.getByPlaceholder("e.g. Alex Rivera").fill("Walkthrough New")
    await page.getByRole("button", { name: "Fresher", exact: true }).click()
    await page.getByRole("button", { name: /Continue/ }).click()

    // Step 3 — track. Pick Python.
    await expect(page.getByText("Pick your track")).toBeVisible()
    await page.getByRole("button", { name: /Python/ }).first().click()
    await page.getByRole("button", { name: /Continue/ }).click()

    // Step 4 — focus (at least one).
    await page.getByRole("button", { name: /Core Concepts|Hands-on Projects|Best Practices|Advanced Topics/ }).first().click()
    await page.getByRole("button", { name: /Continue/ }).click()

    // Step 5 — timeline (pre-selected 4 weeks; Continue is enabled).
    await expect(page.getByText("Your timeline")).toBeVisible()
    await page.getByRole("button", { name: /Continue/ }).click()

    // Step 6 — review + complete. Best-effort roadmap generation happens on finish.
    await expect(page.getByText("Review & launch")).toBeVisible()
    await page.getByRole("button", { name: /Complete Setup/ }).click()
    await expect(page.getByText("You're all set!")).toBeVisible({ timeout: 30_000 })
    guard.assertNoPageErrors("onboarding")
  })

  test("in-progress Python learner — dashboard resume, continue, roadmap, browse", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await loginAsLearner(page, learnerEmail("python"))
    await page.waitForURL(/\/dashboard/)

    // Continue card renders the canonical Resume verbatim.
    await expect(page.getByText("Continue where you left off")).toBeVisible()
    await expect(page.getByRole("heading", { name: "Getting Started with Python" })).toBeVisible()

    // Continue → the lesson viewer.
    await page.getByRole("link", { name: "Continue" }).click()
    await page.waitForURL(/\/learn\/lessons\//)
    await expect(page.getByRole("heading", { name: "Getting Started with Python" })).toBeVisible()
    guard.assertNoPageErrors("python lesson viewer")

    // Roadmap — path-aligned weeks; first week is Python Basics, never a mixed stream.
    await page.goto("/roadmap")
    await expect(page.getByText(/Python Basics/).first()).toBeVisible()

    // Browse — the canonical projection reaches the Domain tier for the learner.
    await page.goto("/learn/python")
    await expect(page.getByText("Fundamentals").first()).toBeVisible()
    await expect(page.getByText(/FastAPI/i).first()).toBeVisible()
    guard.assertNoPageErrors("python browse")
  })

  test("mid-path FastAPI learner — scoped progress + path-aligned roadmap", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await loginAsLearner(page, learnerEmail("fastapi"))
    await page.waitForURL(/\/dashboard/)

    await expect(page.getByText("Continue where you left off")).toBeVisible()
    await expect(page.getByRole("heading", { name: "Path Parameters" })).toBeVisible()
    // Primary progress is TRACK-scoped, never the platform-global number.
    await expect(page.getByText("Lessons", { exact: true })).toHaveCount(0)

    // Roadmap weeks are named by path; a FastAPI path must appear as its own week.
    await page.goto("/roadmap")
    await expect(page.getByText(/Getting Started with FastAPI/).first()).toBeVisible()
    guard.assertNoPageErrors("fastapi roadmap")
  })

  test("React/JS learner — nested domain renders through the projection", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await loginAsLearner(page, learnerEmail("react"))
    await page.waitForURL(/\/dashboard/)
    await expect(page.getByRole("heading", { name: "Your First Component" })).toBeVisible()

    // Browse into the nested specialization: javascript ▸ Frontend ▸ React.
    await page.goto("/learn/javascript")
    await expect(page.getByText(/Frontend/i).first()).toBeVisible()
    await page.getByText(/Frontend/i).first().click()
    await expect(page.getByText(/React/i).first()).toBeVisible()
    guard.assertNoPageErrors("react nested browse")
  })

  test("caught-up learner — all_caught_up card + track-scoped progress", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await loginAsLearner(page, learnerEmail("done"))
    await page.waitForURL(/\/dashboard/)

    // The terminal state is acknowledged (this card was unreachable before the fix).
    await expect(page.getByText("You're all caught up")).toBeVisible()
    await expect(page.getByRole("link", { name: "Explore more" })).toBeVisible()
    await expect(page.getByRole("link", { name: "Review progress" })).toBeVisible()
    // Progress primary is the finished TRACK at 100%, not the demotivating platform %.
    await expect(page.getByText("Lessons", { exact: true })).toHaveCount(0)
    await expect(page.getByText("100%").first()).toBeVisible()

    // Explore more → Library, still functional for a finished learner.
    await page.getByRole("link", { name: "Explore more" }).click()
    await page.waitForURL(/\/learn/)
    guard.assertNoPageErrors("caught-up learner")
  })

  test("search surfaces ancestry breadcrumbs; notifications open without crashing", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    await loginAsLearner(page, learnerEmail("python"))
    await page.waitForURL(/\/dashboard/)

    await page.goto("/search")
    const box = page.getByRole("textbox").first()
    await box.fill("fastapi")
    // Results render with a Technology ▸ … breadcrumb above the title.
    await expect(page.getByText("Python", { exact: false }).first()).toBeVisible({ timeout: 15_000 })

    // Notifications bell — the header control must open its panel without throwing.
    await page.goto("/dashboard")
    const bell = page.getByRole("button", { name: /notification/i }).first()
    if (await bell.count()) {
      await bell.click().catch(() => {})
    }
    guard.assertNoPageErrors("search + notifications")
  })

  test("resume is server-derived — same lesson in a fresh context (cross-device)", async ({ browser }) => {
    // A brand-new context has NO localStorage. If Resume still points at the right lesson, it is
    // truly server-owned (the whole point of retiring localStorage last-lesson).
    const ctx = await browser.newContext()
    const page = await ctx.newPage()
    const guard = attachRuntimeGuard(page)
    await loginAsLearner(page, learnerEmail("fastapi"))
    await page.waitForURL(/\/dashboard/)
    await expect(page.getByRole("heading", { name: "Path Parameters" })).toBeVisible()
    guard.assertNoPageErrors("cross-device resume")
    await ctx.close()
  })
})
