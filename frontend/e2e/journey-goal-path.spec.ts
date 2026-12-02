/*
 * Praxis924 — GOAL JOURNEY ACCEPTANCE PROOF (owner ruling, 2026-08-27).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * THE CONTRACT under test, semantically — not a screenshot comparison:
 *
 *     JD requirements -> GET /goal-path/current -> /journey
 *     -> every requirement has EXACTLY ONE state: PROVEN | TEACHABLE | CONTENT_GAP | UNMAPPED
 *     -> no requirement may disappear.
 *
 * Each scenario reads the REAL API response first (the expected value) and then asserts
 * the rendered `/journey` page reflects it — the same discipline `journey-authority.spec.ts`
 * uses for the Continue-card contract, applied to the Goal Journey instead.
 */
import { test, expect, Page } from "@playwright/test"
import { assertRunningBuild, attachRuntimeGuard, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

const ADMIN_EMAIL = "uiwalk-admin@praxis924.local"
const ADMIN_PASSWORD = "UiWalk#924"

// A fresh, GUARANTEED-empty canonical skill, created once per run — NOT a fixed dev-DB skill
// name. "Agentic AI" was that skill until 2026-08-28's Step 10 acceptance test (rightly)
// published a real lesson for it, which flipped it from content_gap to teachable and broke
// every fixed assumption here. A skill this file creates itself can never be closed by
// someone else's (entirely legitimate) test run.
let gapSkillName = ""

test.beforeAll(async () => {
  await assertRunningBuild()
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: ADMIN_EMAIL, password: ADMIN_PASSWORD }),
  })
  const adminTok = (await auth.json()).access_token
  gapSkillName = `Zz Test Content Gap Skill ${Date.now()}`
  const slug = gapSkillName.toLowerCase().replace(/[^a-z0-9]+/g, "-")
  await fetch(`${API}/admin/skills`, {
    method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${adminTok}` },
    body: JSON.stringify({ slug, name: gapSkillName, description: gapSkillName }),
  })
})

async function makeLearner(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Goal Journey Acceptance" }),
  })
  if (!reg.ok && reg.status !== 409) throw new Error(`register failed: ${reg.status}`)
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  if (!auth.ok) throw new Error(`login failed: ${auth.status}`)
  return (await auth.json()).access_token
}

async function createGoalFromJd(token: string, jdText: string, goalType = "interview_prep") {
  const res = await fetch(`${API}/goal-path/jd`, {
    method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ jd_text: jdText, goal_type: goalType }),
  })
  if (!res.ok) throw new Error(`goal creation failed: ${res.status}`)
  return res.json()
}

async function loginTokenIntoBrowser(page: Page, email: string) {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  await page.fill('input[type="email"]', email)
  await page.fill('input[type="password"]', WALK_PASSWORD)
  await page.click('button[type="submit"]')
  await page.waitForURL(/\/(dashboard|onboarding)/, { timeout: 15_000 })
}

/** A JD shaped like the owner's real incident: a mix of skills Praxis CAN teach (has a
 *  canonical skill + published lesson), a skill it KNOWS about but has no lesson for yet
 *  (content gap — a fresh skill this file creates itself, see `gapSkillName` above), and
 *  skills with no canonical node at all (unmapped — Angular/AWS/etc, never seeded). */
function mixedJd(): string {
  return `Applied AI Full Stack Engineer II (AWS)

Software Engineering:
You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required.

AI / GenAI Engineering:
You will build ${gapSkillName} systems and own RAG Evaluation end to end.

Engineering Practices:
Experience with Angular and AWS Bedrock Fundamentals is a plus.
`
}

test.describe("Goal Journey — the JD's full requirement contract, rendered exhaustively", () => {
  test("Scenario 1+5: every requirement from goal-path/current is visible on /journey — none missing, none duplicated", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-1-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goalPath = await createGoalFromJd(token, mixedJd())

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    const body = page.locator("body")
    // The mapped requirements (proven + teachable + content-gap) each name their skill
    // exactly once as a heading-weight row — read the EXPECTED set from the API, not from
    // eyeballing a screenshot.
    const mappedSkillNames = Array.from(new Set<string>(goalPath.gaps.map((g: any) => g.skill_name as string)))
    expect(mappedSkillNames.length, "premise: the JD produced at least one mapped requirement").toBeGreaterThan(0)
    for (const name of mappedSkillNames) {
      await expect(body, `"${name}" (a real API requirement) must appear on /journey`).toContainText(name)
      const occurrences = await page.getByText(name, { exact: true }).count()
      expect(occurrences, `"${name}" must appear exactly once as its own row, not duplicated`).toBe(1)
    }
    // Unmapped requirements must also be present verbatim, never silently dropped.
    for (const req of goalPath.unmapped_requirements) {
      await expect(body, `unmapped requirement "${req.label}" must still be visible`).toContainText(req.label)
    }
    // The summary counts printed on the page must match the API's own numbers — the page
    // may not invent or drop a count.
    await expect(body).toContainText(`${goalPath.summary.required_skills} requirements`)
    await expect(body).toContainText(`${goalPath.summary.content_gaps} content gap`)
  })

  test("Scenario 2: a teachable requirement's REAL lessons are listed and clickable", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-2-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goalPath = await createGoalFromJd(token, mixedJd())
    const learnItems = goalPath.path.filter((p: any) => p.action === "learn")
    expect(learnItems.length, "premise: at least one requirement is teachable now").toBeGreaterThan(0)
    const firstLesson = learnItems[0]

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    const lessonLink = page.getByRole("link", { name: firstLesson.lesson_title, exact: true })
    await expect(lessonLink, `the real lesson "${firstLesson.lesson_title}" must be a clickable link`).toBeVisible()
    await expect(lessonLink).toHaveAttribute("href", `/learn/lessons/${firstLesson.lesson_id}`)
  })

  test("Scenario 3: a content-gap requirement stays visible, is labelled, and never offers a fake lesson", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-3-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goalPath = await createGoalFromJd(token, mixedJd())
    const gapItems = goalPath.path.filter((p: any) => p.action === "content_gap")
    expect(gapItems.length, "premise: this JD produces at least one content gap (Agentic AI has no seeded lesson)").toBeGreaterThan(0)

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    for (const gap of gapItems) {
      const row = page.locator(`text=${gap.skill_name}`).first()
      await expect(row, `content-gap skill "${gap.skill_name}" must still be visible`).toBeVisible()
    }
    await expect(page.locator("body")).toContainText("Content gap")
    await expect(page.locator("body")).toContainText("admin content queue")
    // The learner-facing promise: no redo required once it is published.
    await expect(page.locator("body")).toContainText("no need to redo onboarding")
  })

  test("Scenario 4: unmapped requirements render under their own labelled section, never merged into taught skills", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-4-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const goalPath = await createGoalFromJd(token, mixedJd())
    expect(goalPath.unmapped_requirements.length, "premise: this JD has requirements with no canonical skill").toBeGreaterThan(0)

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    await expect(page.locator("body")).toContainText("doesn't have a canonical skill for yet")
    for (const req of goalPath.unmapped_requirements) {
      await expect(page.locator("body")).toContainText(req.label)
    }
  })

  test("Scenario 6: refreshing /journey shows the identical path — no redo-onboarding round trip needed", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-6-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    await createGoalFromJd(token, mixedJd())

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")
    // Scoped to the Goal Journey's own container — NOT the whole body, which also carries
    // transient, unrelated UI (a one-shot "Today's mission…" toast, the chat launcher's
    // label) that legitimately differs between the first paint and a reload.
    const panel = page.getByTestId("goal-journey-path")
    const before = await panel.innerText()

    await page.reload()
    await page.waitForLoadState("networkidle")
    const after = await panel.innerText()

    expect(after, "the same goal path must render identically on a plain refresh").toBe(before)
  })

  test("Scenario 7: changing the goal replaces the journey — the old JD's requirements do not leak into the new one", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-7-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    await createGoalFromJd(token, mixedJd(), "interview_prep")

    const secondJd = "Frontend Engineer\n\nYou will own UI Composition across the product.\n"
    const second = await createGoalFromJd(token, secondJd, "job_switch")

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    await expect(page.locator("body")).toContainText(second.title)
    // The first JD's distinctive, unambiguous requirement must not survive into the new goal.
    await expect(page.locator("body")).not.toContainText(gapSkillName)
    await expect(page.locator("body")).not.toContainText("Applied AI Full Stack")
  })

  test("Scenario 8: a proven skill is marked already-proven and is not offered as a fresh lesson", async ({ page }, testInfo) => {
    attachRuntimeGuard(page)
    const email = `goaljourney-8-${testInfo.workerIndex}-${Date.now()}@goalwalk.example.com`
    const token = await makeLearner(email)
    const auth = { Authorization: `Bearer ${token}` }
    const goalPath = await createGoalFromJd(token, mixedJd())
    const learnItem = goalPath.path.find((p: any) => p.action === "learn" && p.lesson_id)
    expect(learnItem, "premise: at least one requirement has a real teachable lesson").toBeTruthy()

    // Earn the evidence the ONLY supported way (ADR 0019's single writer): real exercise
    // attempts against the lesson's own gradeable exercises, submitted correct, the same
    // path a learner's own practice session uses — never a direct DB write.
    const lesson = await (await fetch(`${API}/content/items/${learnItem.lesson_id}`, { headers: auth })).json()
    const exercises = (lesson.exercises ?? []).filter((e: any) => e.exercise_type === "mcq")
    expect(exercises.length, "premise: the lesson has real gradeable exercises").toBeGreaterThan(0)
    for (let i = 0; i < 8; i++) {
      const ex = exercises[i % exercises.length]
      await fetch(`${API}/progress/exercises/${ex.id}/attempt`, {
        method: "POST", headers: { "Content-Type": "application/json", ...auth },
        body: JSON.stringify({ is_correct: true, answer: ex.answer, lesson_id: learnItem.lesson_id }),
      })
    }

    const recomputed = await createGoalFromJd(token, mixedJd())   // re-derive after evidence
    const provenNow = recomputed.gaps.find((g: any) => g.skill_slug === learnItem.skill_slug)
    expect(provenNow?.status, `"${learnItem.skill_name}" must read as already_strong after real evidence`).toBe("already_strong")

    await loginTokenIntoBrowser(page, email)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    const body = page.locator("body")
    await expect(body, `"${learnItem.skill_name}" must show as already proven`).toContainText("Already proven")
    // The proven skill's own lesson list must not still be offered as fresh teaching —
    // its title is elsewhere in "history" language, not under a "lessons available" list.
    const lessonLinkCount = await page.getByRole("link", { name: learnItem.lesson_title, exact: true }).count()
    expect(lessonLinkCount, "a proven skill's lesson must not be re-offered as a fresh 'learn' link").toBe(0)
  })
})
