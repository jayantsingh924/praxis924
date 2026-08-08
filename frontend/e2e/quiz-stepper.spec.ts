/*
 * Praxis924 — D22: the practice quiz is a STEPPER, one question per screen.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * WHY THIS EXISTS: the D22 verification pass found that NO spec asserted the quiz
 * surface's shape at all — the quiz could silently revert to one long scrolling form
 * and every test would still pass. It also locks the owner's ruling (2026-08-08):
 *
 *   "The quiz completion moment must not fire merely because the final answer was
 *    recorded. It fires when the learner advances from the final question via the
 *    final Next action."
 *
 * That ruling is a NEGATIVE assertion — the finish layer must be ABSENT after the
 * last answer — which is exactly the kind of behaviour that regresses unnoticed,
 * because nothing looks broken when a moment fires slightly too early.
 *
 * No version gate here on purpose: this is a UI-behaviour spec for the edit loop,
 * not journey acceptance. It only needs the running stack to serve the built UI.
 */
import { test, expect, Page } from "@playwright/test"

import { WALK_PASSWORD, loginAsLearner, attachRuntimeGuard } from "./support/learner"
import { findQuizLesson, DemoExercise } from "./support/content"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"

/**
 * NOT `learnerEmail()` from the shared support module — that mints `@praxis924.test`
 * addresses, and `EmailStr` rejects the reserved `.test` TLD with a 422, so such an
 * account can only pre-exist, never be registered. This spec creates its own learner,
 * so it needs a domain the validator will actually accept.
 */
/**
 * Unique PER RUN, not just per project. A stable address made the second run inherit the
 * first run's attempts: the options came back already answered and disabled, and — worse for
 * this spec — the ladder had already crossed into `quiz_done` on the earlier run, so there
 * was no crossing left to prove. The finish assertion would then fail for a reason that has
 * nothing to do with the code under test. A crossing can only be observed once per learner,
 * so the learner has to be new.
 */
const RUN = Date.now().toString(36)
const emailFor = (handle: string) => `d22-${handle}-${RUN}@praxis924-e2e.com`

/** A learner of our own, so a shared account's prior attempts can't pre-answer the quiz
 *  (a restored answer changes what the card renders, which would test a different path). */
async function freshLearner(handle: string): Promise<{ email: string; token: string }> {
  const email = emailFor(handle)
  await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: `Quiz ${handle}` }),
  }) // 400 = already exists; either way the login below is the real check.
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  if (!auth.ok) throw new Error(`learner auth failed: ${auth.status}`)
  return { email, token: (await auth.json()).access_token }
}

const position = (p: Page) => p.getByText(/^Question \d+ of \d+$/)
// By ACCESSIBLE NAME, not text: FocusLayer passes "Quiz complete" as `aria-label`, and the
// layer's visible copy is the evidence line ("10 of 10.") — so a `hasText` filter never matches.
const finishLayer = (p: Page) => p.getByRole("dialog", { name: /quiz complete/i })

/** Answer the question on screen the way a learner does — click the option whose text is
 *  the stored answer. Options are shuffled, so this must match on text, never on position. */
async function answerCurrent(page: Page, exercises: DemoExercise[]) {
  // Match on the button's OWN text, with the option letter stripped. Not
  // `getByRole(name: answer, exact: true)`: each option renders as "B <answer>", so an
  // exact accessible-name match never hits — and a non-exact one would substring-match
  // a distractor that merely contains another question's answer.
  const answers = new Set(exercises.map((e) => e.answer.trim()))
  const options = page.locator("li button")
  const count = await options.count()
  for (let i = 0; i < count; i++) {
    const text = (await options.nth(i).textContent())?.replace(/^[A-Z]\s*/, "").trim() ?? ""
    if (answers.has(text)) {
      await options.nth(i).click()
      return
    }
  }
  throw new Error("No option on screen matched any known answer — fixture drift, not a D22 failure.")
}

test.describe("D22 — practice quiz stepper", () => {
  test("one question per screen; the FINAL NEXT completes the quiz, not the final answer", async ({ page }) => {
    const guard = attachRuntimeGuard(page)
    const { email, token } = await freshLearner(`d22-${test.info().project.name}`)
    const { lessonId, exercises } = await findQuizLesson(token, 3)

    await loginAsLearner(page, email)
    await page.goto(`/practice/${lessonId}`)
    await expect(page.getByRole("heading", { name: /practice quiz/i })).toBeVisible()

    // ── ONE question, not a list ────────────────────────────────────────────────
    await expect(position(page)).toBeVisible()
    const label = await position(page).textContent()
    const total = Number(/of (\d+)/.exec(label ?? "")?.[1])
    expect(total).toBeGreaterThanOrEqual(3)
    // The defining assertion: a stepper shows exactly one question card.
    await expect(page.getByText(/^Multiple Choice$|^Fill in the Blank$/)).toHaveCount(1)
    await expect(position(page)).toHaveText(`Question 1 of ${total}`)

    // ── answer → feedback → Next ────────────────────────────────────────────────
    await answerCurrent(page, exercises)
    // Feedback is immediate: the picked option resolves to a verdict on the card.
    await expect(page.getByText(/Show explanation|Correct!|Not quite/i).first()).toBeVisible()
    await page.getByRole("button", { name: /^Next$/ }).click()
    await expect(position(page)).toHaveText(`Question 2 of ${total}`)

    // ── Previous goes back, and the cursor is STABLE (no drift, no skipped card) ─
    await page.getByRole("button", { name: /^Previous$/ }).click()
    await expect(position(page)).toHaveText(`Question 1 of ${total}`)
    await page.getByRole("button", { name: /^Next$/ }).click()
    await expect(position(page)).toHaveText(`Question 2 of ${total}`)
    // Previous is unavailable on the first question rather than silently doing nothing.
    await page.getByRole("button", { name: /^Previous$/ }).click()
    await expect(page.getByRole("button", { name: /^Previous$/ })).toBeDisabled()
    await page.getByRole("button", { name: /^Next$/ }).click()

    // ── walk to the final question, answering each ──────────────────────────────
    for (let i = 2; i <= total; i++) {
      await expect(position(page)).toHaveText(`Question ${i} of ${total}`)
      await answerCurrent(page, exercises)
      if (i < total) await page.getByRole("button", { name: /^Next$/ }).click()
    }

    // ── THE RULING ──────────────────────────────────────────────────────────────
    // Final answer is recorded. The finish moment must NOT be open: the learner is
    // still reading this question's feedback.
    await expect(position(page)).toHaveText(`Question ${total} of ${total}`)
    await expect(finishLayer(page)).toBeHidden()
    // Give the ladder's refetch time to land — if the moment were still wired to the
    // recorded answer, this is where it would appear. Absence must survive the round trip.
    await page.waitForTimeout(2500)
    await expect(finishLayer(page)).toBeHidden()

    // The final control completes the quiz.
    await page.getByRole("button", { name: /^Finish$/ }).click()
    await expect(finishLayer(page)).toBeVisible()

    expect(guard.pageErrors, "uncaught page errors").toEqual([])
  })

  test("a wrong answer still offers 'Ask Lucy about this'", async ({ page }) => {
    const { email, token } = await freshLearner(`d22-lucy-${test.info().project.name}`)
    const { lessonId, exercises } = await findQuizLesson(token, 3)

    await loginAsLearner(page, email)
    await page.goto(`/practice/${lessonId}`)
    await expect(position(page)).toBeVisible()

    // Pick an option that is NOT the stored answer, so the attempt records as wrong.
    const answers = new Set(exercises.map((e) => e.answer))
    const options = page.locator("li button")
    const count = await options.count()
    let clicked = false
    for (let i = 0; i < count; i++) {
      const text = (await options.nth(i).textContent())?.replace(/^[A-Z]\s*/, "").trim() ?? ""
      if (text && !answers.has(text)) {
        await options.nth(i).click()
        clicked = true
        break
      }
    }
    test.skip(!clicked, "every option on this question is a known answer — fixture, not D22")

    await expect(page.getByRole("link", { name: /ask lucy about this/i })).toBeVisible()
  })
})
