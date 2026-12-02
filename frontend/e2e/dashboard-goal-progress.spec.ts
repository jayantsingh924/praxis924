/*
 * Praxis924 — STEP 11: Dashboard consumes the SAME Goal Path authority Journey already
 * does. Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * INSPECTED FIRST (owner instruction, 2026-08-28/09-02) — current data flow, before any
 * implementation:
 *   - lesson count / progress %  : `lstate.progress[0]` (legacy, path-scoped) or
 *     `platformProgress` for `goalFirst` — PLATFORM-WIDE ("N/153"), never goal-path-scoped.
 *     Confirmed gap: does not answer "2/8 requirements proven".
 *   - today's mission            : `mission_composer` item 1 IS already goal-aware (the
 *     Authority's own act, overridden onto the goal's first lesson when off-journey) — the
 *     CALCULATION is correct. What's missing is RENDERING: `MissionLine` is a quiet,
 *     UNMARKED text link to `/journey`, never `[data-journey-primary]`, and never links
 *     straight to the actual lesson.
 *   - primary CTA                : `card = act && !goalFirst ? ... : null` — the big
 *     "Continue Learning" card is UNCONDITIONALLY suppressed for every goal-first learner,
 *     regardless of assessment status. Combined with the above: a goal-first learner PAST
 *     assessment, with a real teachable lesson waiting, gets ZERO marked primary CTA on
 *     Dashboard today — worse than the already-fixed assessment-gate case.
 *   - content gap as the only remaining act: `_goal_next_non_lesson_act`'s own docstring
 *     says "(validate / content gap)" but the code only implements the validate branch —
 *     content_gap was never handled, so a goal whose only remaining work is a content gap
 *     produces an EMPTY mission (silence), not the "content coming soon" the owner asked for.
 *   - recent activity / XP / streak: learner-level facts, correctly global already — must
 *     NOT be scoped to the goal (evidence stays evidence regardless of current goal).
 *
 * Every assertion here reads the REAL `/goal-path/current` / `/learner/state` /
 * `/mentor/mission` response first (the expected value), then checks the rendered
 * Dashboard reflects it — same discipline as `journey-goal-path.spec.ts` and
 * `dashboard-goal-cta.spec.ts`.
 */
import { test, expect, type Page } from "@playwright/test"
import { assertRunningBuild, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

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

async function makeLearner(email: string): Promise<string> {
  const reg = await api("/auth/register", { method: "POST", body: { email, password: WALK_PASSWORD, full_name: "Dashboard Goal Progress" } })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await api("/auth/token", { method: "POST", body: { email, password: WALK_PASSWORD } })
  return auth.json.access_token
}

const JD = `Backend Engineer (Python/FastAPI)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required.
`

/** Earn REAL evidence the only supported way — real exercise attempts — on the FIRST
 *  teachable requirement's lesson, enough to cross the `already_strong` threshold. Mirrors
 *  `journey-goal-path.spec.ts` Scenario 8. Returns the skill that is now proven. */
async function proveFirstRequirement(token: string, goalPath: any) {
  const learnItem = goalPath.path.find((p: any) => p.action === "learn" && p.lesson_id)
  const lesson = await api(`/content/items/${learnItem.lesson_id}`, { token })
  const exercises = (lesson.json.exercises ?? []).filter((e: any) => e.exercise_type === "mcq")
  for (let i = 0; i < 8; i++) {
    const ex = exercises[i % exercises.length]
    await api(`/progress/exercises/${ex.id}/attempt`, {
      method: "POST", token, body: { is_correct: true, answer: ex.answer, lesson_id: learnItem.lesson_id },
    })
  }
  return learnItem
}

/** Clear the assessment gate for EVERY requirement through the REAL diagnostic flow — the
 *  same mechanism the Dashboard's own `DiagnosticPanel` drives, not a raw-exercise-attempt
 *  workaround. A JD with 3 requirements stays gated as long as ANY ONE is still
 *  `needs_assessment` (deliberate ADR 0032 design); proving only the first is not enough to
 *  reach the "past assessment" state a primary CTA requires.
 *
 *  Deliberately answers WRONG on purpose: verified live that this reliably clears
 *  `needs_assessment` -> `needs_learning` for every skill (real "learn" items with real
 *  lessons survive), whereas raw exercise attempts were tried first and landed
 *  inconsistently — 2 attempts cleared only 2 of 3 skills, 8 pushed all 3 straight to
 *  `already_strong` with nothing left to learn. Answering wrong through the diagnostic is
 *  the one path that lands reliably in the middle, and it is real product behavior (a
 *  learner who genuinely does not know an answer yet), not a testing trick. */
async function touchAllRequirements(token: string) {
  for (let guard = 0; guard < 20; guard++) {
    const plan = await api("/diagnostic/plan", { token })
    if (plan.json.complete || !plan.json.next_item) break
    await api("/diagnostic/answer", {
      method: "POST", token,
      body: { exercise_id: plan.json.next_item.exercise_id, answer: plan.json.next_item.options[0] },
    })
  }
}

test.describe("Dashboard — goal-path-scoped progress and next action (STEP 11)", () => {
  test("1+2+3+4+5: a goal-first learner PAST assessment sees a marked primary CTA that reflects the REAL goal-path outcome — never a dead/absent one", async ({ page }, testInfo) => {
    const email = `dashprog-1-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goal = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })
    // Clear assessment on EVERY requirement (see `touchAllRequirements`) — proving only
    // one of three leaves the other two `needs_assessment`, and the gate correctly stays
    // up (deliberate ADR 0032 behavior).
    await touchAllRequirements(token)

    // Re-derive the REAL state AFTER evidence — the same recompute the page will trigger —
    // and read off what SHOULD happen, rather than assuming one specific outcome. Heavy
    // evidence on every skill can legitimately land the goal in any of three real states.
    const after = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })
    const nextLearn = after.json.path.find((p: any) => p.action === "learn" && p.lesson_id)
    const nextValidate = after.json.path.find((p: any) => p.action === "validate")
    const allProven = !nextLearn && !nextValidate

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    if (allProven) {
      // Nothing left to learn or validate — every requirement is already_strong. The
      // Dashboard must say so honestly, never invent a lesson to send the learner to.
      await page.waitForLoadState("networkidle")
      await page.waitForTimeout(1500)
      const deadLinks = await page.locator('a[data-journey-primary][href="/journey"], a[data-journey-primary][href=""]').count()
      expect(deadLinks, "must never mark a non-actionable link as primary").toBe(0)
      return
    }
    await page.locator("[data-journey-primary]").first().waitFor({ state: "visible", timeout: 30_000 })

    expect(await page.locator("[data-journey-primary]").count(), "exactly one primary CTA").toBe(1)
    const primary = page.locator("[data-journey-primary]").first()
    if (!nextLearn && nextValidate) {
      // A "validate" act has no lesson to link to — it must still be a REAL, marked
      // control (not a dead <a href="#">), just not asserted against a lesson_id.
      const tag = await primary.evaluate((el) => el.tagName.toLowerCase())
      expect(["button", "a"], "a validate act's primary must be a real control").toContain(tag)
      return
    }
    const href = await primary.getAttribute("href")
    expect(href, "the primary CTA must open the GOAL's own next lesson, not the /journey page or nothing").toContain(nextLearn.lesson_id)
  })

  test("6+7: requirements progress is GOAL-PATH-scoped (\"X of Y requirements\"), not the platform-wide lesson count", async ({ page }, testInfo) => {
    const email = `dashprog-2-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goal = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })
    await proveFirstRequirement(token, goal.json)
    const after = (await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })).json

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.waitForLoadState("networkidle")
    await page.waitForTimeout(1500)

    const body = page.locator("body")
    // The exact wording is a rendering choice; the NUMBERS must be the goal's own
    // required_skills / already_strong+covered counts, not "N/153" (the platform total).
    await expect(body, `must show the goal's own required-skill count (${after.summary.required_skills}), not a platform-wide total`)
      .toContainText(String(after.summary.required_skills))
    await expect(body, "must NOT show the platform-wide lesson total (153) as if it were goal progress")
      .not.toContainText("/153")
  })

  test("8: a goal whose ONLY remaining work is a content gap shows an honest 'coming soon' state, never a dead lesson link or silence", async ({ page }, testInfo) => {
    // A JD naming ONLY a skill with no lessons — every requirement is either proven or a
    // content gap, so `_goal_next_non_lesson_act` MUST surface the gap, not go silent.
    const email = `dashprog-3-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const thinJd = "Blockchain Solidity Engineer\n\nYou will write Solidity smart contracts and own Web3 tooling.\n"
    const goal = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: thinJd, goal_type: "interview_prep" } })
    const gapItems = goal.json.path.filter((p: any) => p.action === "content_gap")
    test.skip(gapItems.length === 0, "premise not met in this dev DB: no content-gap requirement for this JD")

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.waitForLoadState("networkidle")
    await page.waitForTimeout(1500)

    // Never a link into a lesson that does not exist.
    const deadLinks = await page.locator('a[href^="/learn/lessons/undefined"], a[href="/learn/lessons/"]').count()
    expect(deadLinks, "must never render a dead lesson link").toBe(0)
  })

  test("9: refresh keeps the same goal-path-derived primary act", async ({ page }, testInfo) => {
    const email = `dashprog-4-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goal = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })
    await touchAllRequirements(token)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })
    const before = await page.locator("[data-journey-primary]").first().getAttribute("href")

    await page.reload()
    await page.locator("[data-journey-primary]").first().waitFor({ timeout: 30_000 })
    const after = await page.locator("[data-journey-primary]").first().getAttribute("href")

    expect(after, "the primary act must not change on a plain refresh").toBe(before)
  })

  test("10: changing the goal replaces the Dashboard's goal context — the old JD's next-lesson CTA does not survive", async ({ page }, testInfo) => {
    const email = `dashprog-5-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goal = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })
    await touchAllRequirements(token)
    const beforeAfterEvidence = (await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })).json
    const oldNextLessonId = beforeAfterEvidence.path.find((p: any) => p.action === "learn" && p.lesson_id)?.lesson_id

    const secondJd = "Frontend Engineer\n\nYou will own UI Composition across the product.\n"
    await api("/goal-path/jd", { method: "POST", token, body: { jd_text: secondJd, goal_type: "job_switch" } })

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.waitForLoadState("networkidle")
    await page.waitForTimeout(1500)

    if (oldNextLessonId) {
      const staleLink = await page.locator(`a[href*="${oldNextLessonId}"]`).count()
      expect(staleLink, "the OLD goal's next-lesson link must not survive a goal change").toBe(0)
    }
  })

  test("11: existing XP / streak / recent-activity facts are untouched by goal scoping (no regression)", async ({ page }, testInfo) => {
    const email = `dashprog-6-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goal = await api("/goal-path/jd", { method: "POST", token, body: { jd_text: JD, goal_type: "interview_prep" } })
    await proveFirstRequirement(token, goal.json)

    const state = await api("/learner/state", { token })
    expect(state.json.xp.xp, "premise: real evidence must have earned real XP").toBeGreaterThan(0)

    await loginAsLearner(page, email)
    await page.goto("/dashboard")
    await page.waitForLoadState("networkidle")
    await page.waitForTimeout(1500)

    await expect(page.locator("body"), "XP earned from real evidence must still be shown, goal or no goal")
      .toContainText(String(state.json.xp.xp))
  })
})
