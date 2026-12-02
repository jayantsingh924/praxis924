/*
 * Praxis924 — ONBOARDING WIZARD -> JOURNEY ENTRY POINT (closes the handoff's explicit
 * "OPEN — Onboarding as the journey entry point (do NOT mark green)" item, JD shape).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHAT WAS ALREADY VERIFIED (handoff, "VERIFIED"): `POST /goal-path/intent` for all three
 * shapes via API; 6 service tests; and in a browser, that picking an intent persists it and
 * that Skill Enhancement correctly skips the JD step.
 *
 * WHAT WAS NOT (handoff, "NOT VERIFIED — the gap"): **wizard finish -> `buildJourney()` ->
 * GoalTarget -> the learner's journey, in a real browser.** Four Playwright drivers failed on
 * this page before — on Lucy's welcome beat, the language chooser, and the acknowledgement
 * screen — and automation was stopped on budget grounds, NOT because the flow was broken.
 * Step 14's Phase 1 has since driven this exact wizard to finish successfully; this file
 * reuses that proven driver and carries it one step further, to `/journey`.
 *
 * SCOPE, deliberately not expanded (owner, 2026-09-10): the JD / job-intent shape only, in a
 * fresh browser. Skill Enhancement, Certification, and "redo onboarding into a DIFFERENT
 * intent" stay open sub-items of the same handoff entry and are NOT claimed by this file.
 * No new behaviour is invented here: every assertion compares the rendered Journey against
 * the SAME canonical `/goal-path/current` + `/learner/state` the product already computes.
 */
import { test, expect, type Page } from "@playwright/test"
import { assertRunningBuild, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

const JD = `Senior Backend Engineer (Python)

You will own HTTP API design end to end and design REST resource endpoints for our platform.
Strong error handling is required across every service you ship.
`

async function api(path: string, opts: { method?: string; token?: string; body?: unknown } = {}) {
  const res = await fetch(`${API}${path}`, {
    method: opts.method || "GET",
    headers: {
      ...(opts.body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(opts.token ? { Authorization: `Bearer ${opts.token}` } : {}),
    },
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  })
  const text = await res.text()
  return { status: res.status, ok: res.ok, json: text ? JSON.parse(text) : null }
}

async function loginAsLearner(page: Page, email: string) {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  await page.fill('input[type="email"]', email)
  await page.fill('input[type="password"]', WALK_PASSWORD)
  await page.click('button[type="submit"]')
  await page.waitForURL(/\/(dashboard|onboarding)/, { timeout: 30_000 })
}

test.describe.serial("Onboarding wizard is the Journey's entry point (JD shape, fresh browser)", () => {
  let learnerEmail: string
  let learnerToken: string
  let goalId: string

  test("1-6: a fresh learner completes the REAL wizard (intent -> JD -> Done) and an active Goal exists", async ({ page }) => {
    test.setTimeout(300_000)
    learnerEmail = `obentry-${Date.now()}@goalwalk.example.com`

    const reg = await api("/auth/register", { method: "POST", body: { email: learnerEmail, password: WALK_PASSWORD, full_name: "Onboarding Entry" } })
    expect(reg.ok, "registration must succeed").toBe(true)
    learnerToken = (await api("/auth/token", { method: "POST", body: { email: learnerEmail, password: WALK_PASSWORD } })).json.access_token

    // (1) fresh learner: nothing exists yet — this is what makes the rest a real creation proof.
    expect((await api("/goal-path/current", { token: learnerToken })).status, "a fresh learner has no goal").toBe(404)

    // (2) the REAL onboarding wizard, driven exactly as it renders — the three screens that
    // defeated the earlier drivers are handled explicitly, in order.
    await loginAsLearner(page, learnerEmail)
    await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })

    const begin = page.getByRole("button", { name: /let's begin/i }).first()   // Lucy's welcome beat
    if (await begin.count()) await begin.click()
    const english = page.getByRole("button", { name: /^english$/i }).first()    // language chooser
    if (await english.isVisible({ timeout: 5_000 }).catch(() => false)) await english.click()

    // (3) the job/JD intent.
    await page.getByRole("button", { name: /job \/ tech switch/i }).first().click()
    await page.getByRole("button", { name: /^continue$/i }).first().click()

    // Skill Enhancement is the only intent that asks for a track, so a job intent goes
    // straight to experience -> weekly commitment -> the JD screen.
    await page.getByRole("button", { name: /^fresher$/i }).first().click()
    await page.getByRole("button", { name: /^continue$/i }).first().click()
    await page.getByRole("button", { name: /4–6 hrs|4-6 hrs/i }).first().click()
    await page.getByRole("button", { name: /^continue$/i }).first().click()

    // (4) submit the JD through the real textarea.
    await page.locator("textarea").fill(JD)
    await expect(page.getByRole("button", { name: /^done$/i })).toBeEnabled({ timeout: 5_000 })
    await page.getByRole("button", { name: /^done$/i }).click()

    // (5) onboarding completes. The completion screen depends on BOTH the Goal Engine
    // (buildJourney — what this test is about) and the legacy roadmap builder, a separate
    // LLM call whose failure must not be read as this path failing; the AUTHORITATIVE check
    // is the API below, not the screen's copy.
    await Promise.race([
      page.getByRole("button", { name: /see my path/i }).waitFor({ state: "visible", timeout: 180_000 }),
      page.getByText(/could not build|failed/i).waitFor({ state: "visible", timeout: 180_000 }),
    ]).catch(() => {})

    // (6) THE GAP THIS FILE EXISTS TO CLOSE: wizard finish -> buildJourney() -> a real,
    // persisted GoalTarget, created from a browser, never from an API call.
    await expect.poll(async () => (await api("/goal-path/current", { token: learnerToken })).status,
      { timeout: 60_000, message: "the wizard's own finish must create a real GoalTarget" }).toBe(200)

    const goalPath = (await api("/goal-path/current", { token: learnerToken })).json
    goalId = goalPath.goal_id
    expect(goalId, "a goal id must exist").toBeTruthy()
    expect(goalPath.title, "the goal's target must come from the submitted JD").toContain("Senior Backend Engineer")

    const profile = await api("/users/me", { token: learnerToken })
    expect(profile.json.goal, "the intent the learner picked is what was stored").toBe("job_switch")
    expect(profile.json.onboarding_completed, "onboarding is complete").toBe(true)

    const state = await api("/learner/state", { token: learnerToken })
    expect(state.json.current_journey?.kind, "the Journey Authority must resolve to the GOAL, not a legacy track").toBe("goal")
    expect(state.json.current_journey?.goal_id, "and to the SAME goal the wizard just created").toBe(goalId)
  })

  test("7-8: /journey in a FRESH browser renders that same goal's COMPLETE roadmap — every requirement, none missing", async ({ page }) => {
    const goalPath = (await api("/goal-path/current", { token: learnerToken })).json
    expect(goalPath.goal_id, "same goal as the wizard created — no second goal appeared").toBe(goalId)

    // A fresh Playwright context: nothing carried over from the wizard's own session.
    await loginAsLearner(page, learnerEmail)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    const panel = page.getByTestId("goal-journey-path")
    await expect(panel, "the goal journey must render (not the legacy explorer)").toBeVisible({ timeout: 15_000 })
    await expect(page.locator("body"), "the Journey must name the goal the JD created").toContainText(goalPath.title)

    // Expected set read from the API, then asserted in the DOM — never a hardcoded list.
    const mappedSkillNames = Array.from(new Set<string>(goalPath.gaps.map((g: any) => g.skill_name as string)))
    expect(mappedSkillNames.length, "premise: the JD produced at least one mapped requirement").toBeGreaterThan(0)
    for (const name of mappedSkillNames) {
      await expect(page.locator("body"), `requirement "${name}" must be on /journey`).toContainText(name)
    }
    for (const req of goalPath.unmapped_requirements) {
      await expect(page.locator("body"), `unmapped requirement "${req.label}" must still be shown, never dropped`).toContainText(req.label)
    }
  })

  test("9: the first actionable state is whatever the EXISTING authority dictates — assessment or lesson, never invented", async ({ page }) => {
    const goalPath = (await api("/goal-path/current", { token: learnerToken })).json
    const mission = await api("/mentor/mission", { token: learnerToken })
    const gateUp = goalPath.gaps.some((g: any) => g.status === "needs_assessment")

    await loginAsLearner(page, learnerEmail)
    await page.goto("/dashboard")
    await page.waitForLoadState("networkidle")

    const marked = page.locator("[data-journey-primary]")
    await expect(marked, "exactly one primary action").toHaveCount(1)
    const act = await marked.getAttribute("data-journey-act")
    if (gateUp) {
      // ADR 0032: with no evidence yet, the assessment gate legitimately owns the primary and
      // carries no journey act. This is the state a brand-new learner is SUPPOSED to land in.
      expect(act, "a just-onboarded learner's first action is the assessment gate").toBeNull()
    } else {
      expect(act, "otherwise the primary must be the Authority's own act, not a second opinion").toBe(mission.json.items[0].act)
    }
  })

  test("10: a refresh keeps the SAME journey — same goal, same rendered roadmap", async ({ page }) => {
    await loginAsLearner(page, learnerEmail)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")
    const panel = page.getByTestId("goal-journey-path")
    const before = await panel.innerText()

    await page.reload()
    await page.waitForLoadState("networkidle")
    const after = await page.getByTestId("goal-journey-path").innerText()

    expect(after, "the same goal journey must render identically after a plain refresh").toBe(before)
    expect((await api("/goal-path/current", { token: learnerToken })).json.goal_id,
      "and it is still the same goal — nothing was rebuilt or recreated").toBe(goalId)
  })

  test("11: no legacy learning-track content appears — the goal is the authority, not a track", async ({ page }) => {
    // A JD/role goal never sets `learning_track` (Pass 1). If the legacy track roadmap were
    // still the authority, this is exactly where it would show: the "Map my road" build
    // affordance, or a track the learner never chose.
    const profile = await api("/users/me", { token: learnerToken })
    expect(profile.json.learning_track ?? "", "a JD goal must not have adopted a legacy track").toBe("")

    await loginAsLearner(page, learnerEmail)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    const body = page.locator("body")
    await expect(body, "the legacy 'build me a track roadmap' flow must never be offered to a goal-first learner")
      .not.toContainText("Map my road")
    await expect(page.getByTestId("goal-journey-path"), "the goal journey is what renders instead").toBeVisible()
  })
})
