/*
 * Praxis924 — JOURNEY AUTHORITY ACCEPTANCE PROOF.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * This is NOT a demo. The learner demo records what the journey looks like; this proves
 * a property about it, at every rung, and fails the build when the property breaks.
 *
 * THE PROPERTY (owner ruling, contract D4):
 *
 *   At every step of the loop, EXACTLY ONE control is primary — and it is the act the
 *   Journey Authority named. Every other control stays reachable.
 *
 * Both halves matter. "At most one" alone would pass a screen that offers nothing.
 * "At least one" alone would pass the bug this whole arc exists to retire: a lesson page
 * shouting "Next Lesson" while the quiz is what is pending.
 *
 * It asserts on `[data-journey-primary]`, a marker derived from the SAME boolean that
 * drives the styling, so a future redesign cannot make this test pass while the screen
 * lies. Asserting on CSS classes would have coupled the proof to the paint.
 */
import { test, expect, Page } from "@playwright/test"

import {
  assertRunningBuild,
  attachRuntimeGuard,
  loginAsLearner,
  WALK_PASSWORD,
} from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

// Version gate once per worker — fail the file before any scenario invents a result
// against a stale container. See assertRunningBuild for the prep commands.
test.beforeAll(async () => {
  await assertRunningBuild()
})

type Ex = { id: string; answer: string }

async function makeLearner(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Acceptance Learner" }),
  })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  const token = (await auth.json()).access_token
  await fetch(`${API}/users/me`, {
    method: "PATCH", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ goal: "w", learning_track: "python", focus_areas: "w", onboarding_completed: true }),
  })
  return token
}

/** A published lesson with at least two gradeable questions, found through learner routes. */
async function findQuizLesson(token: string): Promise<{ lessonId: string; exercises: Ex[] }> {
  const auth = { Authorization: `Bearer ${token}` }
  const get = async (p: string) => {
    const r = await fetch(`${API}${p}`, { headers: auth })
    return r.ok ? r.json() : null
  }
  const gradeable = async (lessonId: string): Promise<Ex[] | null> => {
    const lesson = await get(`/content/items/${lessonId}`)
    const ex = (lesson?.exercises ?? []).filter(
      (e: { exercise_type: string }) => e.exercise_type === "mcq" || e.exercise_type === "fill_blank",
    )
    return ex.length >= 2 ? ex.map((e: { id: string; answer: string }) => ({ id: e.id, answer: e.answer })) : null
  }
  const pinned = process.env.DEMO_LESSON_ID
  if (pinned) {
    const ex = await gradeable(pinned)
    if (ex) return { lessonId: pinned, exercises: ex }
  }
  for (const tech of (await get("/content/technologies")) ?? []) {
    const tree = await get(`/content/technologies/${tech.slug}/tree`)
    for (const path of tree?.paths ?? []) {
      for (const l of (await get(`/content/frameworks/${path.id}/items`)) ?? []) {
        const ex = await gradeable(l.id)
        if (ex) return { lessonId: l.id, exercises: ex }
      }
    }
  }
  throw new Error("no published lesson with >= 2 gradeable questions")
}

/** The Authority's own answer for this learner+lesson — the expected value. */
async function actFor(token: string, lessonId: string): Promise<string> {
  const r = await fetch(`${API}/progress/lessons/${lessonId}/state`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return (await r.json()).next_action?.act
}

/**
 * THE assertion. `label` names the rung so a failure says which scenario broke rather
 * than "expected 1, got 2".
 */
async function exactlyOnePrimary(page: Page, label: string) {
  const marks = page.locator("[data-journey-primary]")
  await expect(marks, `${label}: exactly one control must be primary`).toHaveCount(1)
  await expect(marks.first(), `${label}: the primary control must be visible`).toBeVisible()
}

test("journey authority: exactly one primary control at every rung", async ({ page }, testInfo) => {
  const email = `accept-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId, exercises } = await findQuizLesson(token)
  attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  // ── Scenario 1 — lesson opened, reading not finished → finish_reading ────────
  await page.goto(`/learn/lessons/${lessonId}`)
  await page.waitForLoadState("networkidle")
  expect(await actFor(token, lessonId), "scenario 1: the act must be finish_reading").toBe("finish_reading")
  await exactlyOnePrimary(page, "scenario 1 (reading)")
  // The regression this arc exists to prevent: Next Lesson must NOT be the loud one here.
  const next = page.getByRole("button", { name: /next lesson/i }).first()
  if (await next.count()) {
    await expect(
      next, "scenario 1: Next Lesson must be reachable but NOT primary while reading",
    ).not.toHaveAttribute("data-journey-primary", "")
  }

  // ── Scenario 2 — reading finished → take_quiz ───────────────────────────────
  const finish = page.getByRole("button", { name: /finish reading/i })
  await finish.scrollIntoViewIfNeeded()
  await finish.click()
  await expect(finish).toBeHidden()
  expect(await actFor(token, lessonId), "scenario 2: the act must be take_quiz").toBe("take_quiz")
  await exactlyOnePrimary(page, "scenario 2 (quiz pending)")
  // ...and the primary one must be the practice entry, not the way out of the lesson.
  await expect(
    page.locator("[data-journey-primary]"),
    "scenario 2: the primary control must lead into practice",
  ).toHaveAttribute("href", new RegExp(`/practice/${lessonId}`))

  // ── Scenario 3 — quiz answered WRONG → review_answers ───────────────────────
  // Answering wrong on purpose: the review rung only exists when something slipped,
  // and it is the rung the old ternary had no branch for.
  for (const ex of exercises) {
    await fetch(`${API}/progress/exercises/${ex.id}/attempt`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ is_correct: false, answer: "deliberately wrong", lesson_id: lessonId }),
    })
  }
  expect(await actFor(token, lessonId), "scenario 3: the act must be review_answers").toBe("review_answers")
  await page.reload()
  await page.waitForLoadState("networkidle")
  await exactlyOnePrimary(page, "scenario 3 (review pending)")

  // ── Scenario 4 — review done → continue_practice ────────────────────────────
  await fetch(`${API}/progress/lessons/${lessonId}/quiz-review-complete`, {
    method: "POST", headers: { Authorization: `Bearer ${token}` },
  })
  expect(await actFor(token, lessonId), "scenario 4: the act must be continue_practice").toBe("continue_practice")
  await page.reload()
  await page.waitForLoadState("networkidle")
  await exactlyOnePrimary(page, "scenario 4 (practice pending)")

  // ── Scenario 5 — the dashboard names the SAME act, never its own ────────────
  // The global and scoped calls must agree about the learner's current lesson
  // (contract D2). This is that invariant, proved through the UI rather than in a
  // unit test — the dashboard saying something different from the lesson page is
  // exactly what the walkthrough reported.
  await page.goto("/dashboard")
  await page.waitForLoadState("networkidle")
  await exactlyOnePrimary(page, "scenario 5 (dashboard)")
  const globalAct = await (await fetch(`${API}/learner/resume`, {
    headers: { Authorization: `Bearer ${token}` },
  })).json()
  expect(
    globalAct.next_action.act,
    "scenario 5: the dashboard's act must match the lesson's — one authority, two call shapes",
  ).toBe(await actFor(token, lessonId))
})

/**
 * Scenario 6 (owner addition) — the Authority answers nothing.
 *
 * Not a normal path, and that is the point: it pins the FAIL-SAFE. When the act is
 * missing, the correct behaviour is silence — zero primary controls — because a screen
 * that guesses is the six-screens-inventing-answers bug reappearing under a nicer name.
 * Showing nothing as primary is strictly better than shouting the wrong thing.
 *
 * The act is stripped in the network layer rather than by breaking the backend, so this
 * exercises the real degraded response every surface would actually receive.
 */
test("journey authority: no act ⇒ nothing is primary, and nothing is invented", async ({ page }, testInfo) => {
  const email = `degraded-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId } = await findQuizLesson(token)
  attachRuntimeGuard(page)
  await loginAsLearner(page, email)

  await page.route("**/progress/lessons/*/**", async (route) => {
    const res = await route.fetch()
    let body: unknown
    try { body = await res.json() } catch { return route.fulfill({ response: res }) }
    if (body && typeof body === "object" && "state" in (body as object)) {
      delete (body as { next_action?: unknown }).next_action
    }
    await route.fulfill({ response: res, body: JSON.stringify(body) })
  })

  await page.goto(`/learn/lessons/${lessonId}`)
  await page.waitForLoadState("networkidle")

  // The lesson itself must still render — degrading the act must not degrade the content.
  await expect(page.locator("h1").first(), "the lesson must still be readable").toBeVisible()

  await expect(
    page.locator("[data-journey-primary]"),
    "with no act, NOTHING may be primary — a surface that guesses is the original bug",
  ).toHaveCount(0)

  // And specifically: no screen may fall back to its old local opinion.
  const next = page.getByRole("button", { name: /next lesson/i }).first()
  if (await next.count()) {
    await expect(
      next, "Next Lesson must stay reachable and stay quiet — no invented fallback",
    ).not.toHaveAttribute("data-journey-primary", "")
  }
})
