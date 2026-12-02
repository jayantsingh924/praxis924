/*
 * Praxis924 — Dashboard CTA, for a learner with an ACTIVE GOAL (owner ruling, 2026-08-28).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * `dashboard-ia-runtime.spec.ts` already proves the D1-D7 contract (exactly one primary CTA,
 * Lucy never invents a destination, F4 no-heartbeat) for the LEGACY track-based learner, using
 * the seeded `walk-*` fixture accounts (`seed_walkthrough_learners.py`). This file proves the
 * SAME contract for a GOAL-first learner instead — self-contained, fresh-registered learners
 * (no seed-script dependency), because the owner's specific ask this pass was: does the
 * Dashboard's one primary CTA actually come from the Goal/Journey Authority, not something
 * unrelated to `/goal-path`?
 *
 * NOT a redesign check — the Dashboard is frozen (D1-D7). This only asks: for a learner whose
 * journey IS a goal, does the existing contract still hold, end to end through the real stack?
 */
import { test, expect, type Page } from "@playwright/test"
import { assertRunningBuild, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

async function makeGoalLearner(email: string, jdText: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Dashboard Goal CTA" }),
  })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  const token = (await auth.json()).access_token
  const goal = await fetch(`${API}/goal-path/jd`, {
    method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ jd_text: jdText, goal_type: "interview_prep" }),
  })
  if (!goal.ok) throw new Error(`goal creation failed: ${goal.status}`)
  return token
}

async function resumeAct(token: string): Promise<{ act: string | null; lessonId: string | null }> {
  const r = await fetch(`${API}/learner/resume`, { headers: { Authorization: `Bearer ${token}` } })
  const j = await r.json()
  return { act: j.next_action?.act ?? null, lessonId: j.next_action?.lesson_id ?? null }
}

/** Same collection logic as dashboard-ia-runtime.spec.ts's `inventory()` — kept local rather
 *  than imported so this file has no coupling to that spec's internal helper signatures. */
async function primaryCtaCount(page: Page): Promise<number> {
  return page.locator("[data-journey-primary]").count()
}

async function primaryCtaAct(page: Page): Promise<string | null> {
  const el = page.locator("[data-journey-primary]").first()
  return el.getAttribute("data-journey-act").catch(() => null)
}

/** Lucy must never render a SECOND destination-shaped control outside her own launcher. */
async function lucyInventedDestination(page: Page): Promise<boolean> {
  return page.evaluate(() => {
    const host = document.querySelector("[data-testid='lucy-host']")
    if (!host) return false
    const directive = /browse|curriculum|library|explore|roadmap|practice|continue|start learning/i
    return Array.from(host.querySelectorAll<HTMLElement>("button, a[href]")).some((el) => {
      if (el.hasAttribute("data-journey-primary") || el.closest("[data-journey-primary]")) return false
      const text = (el.innerText || el.getAttribute("aria-label") || "").trim()
      if (/ask lucy|talk to lucy|chat with/i.test(text)) return false
      const href = (el.getAttribute("href") || "").toLowerCase()
      if (href.includes("/chat")) return false
      return directive.test(text) || /\/learn|\/practice|\/roadmap/.test(href)
    })
  })
}

const JD = `Backend Engineer (Python/FastAPI)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required.
`

test.describe("Dashboard CTA — goal-first learner (D1-D7, applied to the Goal Journey)", () => {
  test("exactly one primary CTA, and it is either the Authority's own act or the assessment gate — never something /goal-path-unrelated", async ({ page }, testInfo) => {
    // FINDING (2026-08-28): a brand-new goal's skills all start `needs_assessment`, and
    // `dashboard/page.tsx` deliberately gates `MissionLine` OFF while assessment is pending
    // (an earlier pass's fix for "don't let a learner start a lesson before Praxis has
    // checked what they already know") — so the Authority's raw `resume.next_action` is NOT
    // what the Dashboard shows in that state, on purpose. `DiagnosticPanel`'s "Start" is the
    // correct primary in that state; it did not carry `[data-journey-primary]` until this
    // pass (fixed in diagnostic-panel.tsx). Both are legitimate outcomes of the SAME
    // contract; a stray THIRD thing (e.g. a generic "Browse curriculum" link) would not be.
    const email = `dashcta-1-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeGoalLearner(email, JD)
    const { act: authorityAct, lessonId: authorityLessonId } = await resumeAct(token)
    expect(authorityAct, "premise: the Journey Authority has computed a real act for this goal").toBeTruthy()

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.locator("[data-journey-primary]").first().waitFor({ state: "visible", timeout: 30_000 })

    expect(await primaryCtaCount(page), "exactly one primary CTA").toBe(1)
    const primary = page.locator("[data-journey-primary]").first()
    const onScreenAct = await primaryCtaAct(page)
    const primaryText = (await primary.innerText()).trim()
    const isAssessmentGate = primaryText === "Start" && onScreenAct === null

    if (isAssessmentGate) {
      // Confirm this is the LEGITIMATE reason, not a silent fallback masking a real bug:
      // the plan really has unassessed skills for THIS goal.
      const planRes = await fetch(`${API}/diagnostic/plan`, { headers: { Authorization: `Bearer ${token}` } })
      const plan = await planRes.json()
      expect(plan.complete, "the assessment gate must only be primary while it is genuinely incomplete").toBe(false)
    } else {
      expect(onScreenAct, "when not the assessment gate, the CTA act must equal the Authority's own act, verbatim").toBe(authorityAct)
      if (authorityLessonId) {
        const href = await primary.getAttribute("href")
        expect(href, "a lesson act's CTA must link to that exact lesson").toContain(authorityLessonId)
      }
    }
  })

  test("refresh keeps the same primary act", async ({ page }, testInfo) => {
    const email = `dashcta-2-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    await makeGoalLearner(email, JD)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })
    const before = await primaryCtaAct(page)

    await page.reload()
    await page.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })
    const after = await primaryCtaAct(page)

    expect(after, "the act must not change on a plain refresh").toBe(before)
    expect(await primaryCtaCount(page), "still exactly one, after refresh").toBe(1)
  })

  test("a second tab agrees with the first", async ({ page, context }, testInfo) => {
    const email = `dashcta-3-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    await makeGoalLearner(email, JD)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })
    const actA = await primaryCtaAct(page)

    const tabB = await context.newPage()
    await tabB.goto("/dashboard")
    await tabB.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })
    const actB = await primaryCtaAct(tabB)

    expect(actB, "two tabs of the SAME goal-first learner must agree on the primary act").toBe(actA)
  })

  test("Lucy never invents a second destination-shaped control alongside the Authority's primary", async ({ page }, testInfo) => {
    const email = `dashcta-4-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    await makeGoalLearner(email, JD)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })

    expect(await lucyInventedDestination(page), "Lucy's own host must carry no second directive control").toBe(false)
  })

  test("desktop and mobile: the primary CTA renders above the fold", async ({ page }, testInfo) => {
    const email = `dashcta-5-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    await makeGoalLearner(email, JD)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    const primary = page.locator("[data-journey-primary]").first()
    await primary.waitFor({ state: "visible", timeout: 30_000 })

    const box = await primary.boundingBox()
    expect(box, "the primary CTA must have a real, visible bounding box").toBeTruthy()
    const viewport = page.viewportSize()
    if (box && viewport) {
      expect(box.y, `primary CTA top (${box.y}) must be within the ${viewport.height}px viewport`).toBeLessThan(viewport.height)
    }
  })

  test("a goal with NO teachable content yet still shows at most one primary CTA, never a stray second one", async ({ page }, testInfo) => {
    // An intentionally thin JD: everything in it is either unmapped or a content gap in the
    // seeded dev graph, so there is nothing to "continue" — the honest state is a validate/
    // content-gap act or the cold-start empty state, never an invented lesson.
    const thinJd = "Blockchain Solidity Engineer\n\nYou will write Solidity smart contracts and own Web3 tooling.\n"
    const email = `dashcta-6-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    await makeGoalLearner(email, thinJd)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.locator("h1").first().waitFor({ timeout: 30_000 })
    await page.waitForTimeout(1500)   // let the mission/act resolve before counting

    const count = await primaryCtaCount(page)
    expect(count, "never more than one primary CTA, even with a thin/uncovered goal").toBeLessThanOrEqual(1)
  })
})
