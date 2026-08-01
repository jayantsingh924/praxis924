/*
 * Praxis924 — the LEARNER DEMO: a recorded walkthrough of the current journey.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * WHY THIS EXISTS (owner, 2026-07-31): every phase should end with a short
 * "before → after" learner demo — living proof for debugging, for onboarding
 * contributors, and for showing progress. A hand-recorded screencast rots the
 * day the UI changes; this records itself, every run, against the real stack.
 *
 * It is a DEMO first and a regression test second: it asserts only the promises
 * the journey makes out loud, so it fails when the learner experience breaks —
 * not when a class name moves.
 *
 * Run:  npx playwright test learner-demo --project=desktop
 * Out:  test-results/<name>/video.webm  +  test-results/demo/*.png (numbered)
 */
import { expect, test, type Page } from "@playwright/test"
import { attachRuntimeGuard, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"

// Video + full-page stills for the whole file. The SW is blocked because a
// cached production chunk would silently record a stale UI (2026-07-31 incident).
test.use({ video: "on", serviceWorkers: "block" })
test.setTimeout(240_000)

async function makeLearner(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Demo Learner" }),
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

/**
 * A published lesson that actually has gradeable questions — the demo needs one.
 * Discovered through the learner's OWN routes (technologies → domains → paths →
 * items), so the demo can never pass against content a learner couldn't reach.
 * `DEMO_LESSON_ID` short-circuits it on a machine with a known fixture.
 */
type DemoExercise = { id: string; answer: string }

async function findQuizLesson(token: string): Promise<{ lessonId: string; exercises: DemoExercise[] }> {
  const auth = { Authorization: `Bearer ${token}` }
  const get = async (path: string) => {
    const r = await fetch(`${API}${path}`, { headers: auth })
    return r.ok ? r.json() : null
  }
  // Carries each question's real answer text: the demo must answer the way a
  // learner does (the stored answer IS an option), or it would exercise a path
  // no learner can reach.
  const gradeable = async (lessonId: string) => {
    const lesson = await get(`/content/items/${lessonId}`)
    const ex = (lesson?.exercises ?? []).filter(
      (e: { exercise_type: string }) => e.exercise_type === "mcq" || e.exercise_type === "fill_blank",
    )
    return ex.length >= 2
      ? ex.map((e: { id: string; answer: string }) => ({ id: e.id, answer: e.answer }))
      : null
  }

  const pinned = process.env.DEMO_LESSON_ID
  if (pinned) {
    const ex = await gradeable(pinned)
    if (ex) return { lessonId: pinned, exercises: ex }
  }

  for (const tech of (await get("/content/technologies")) ?? []) {
    const domains = (await get(`/content/technologies/${tech.slug}/domains`)) ?? []
    const queue = [...domains]
    while (queue.length) {
      const d = queue.shift()
      queue.push(...(d.children ?? []))
      for (const fw of d.frameworks ?? []) {
        for (const item of ((await get(`/content/frameworks/${fw.id}/items`)) ?? []).slice(0, 8)) {
          const ex = await gradeable(item.id)
          if (ex) return { lessonId: item.id, exercises: ex }
        }
      }
    }
  }
  throw new Error("no reachable published lesson with gradeable exercises — seed content first")
}

let shot = 0
async function capture(page: Page, name: string) {
  shot += 1
  await page.screenshot({
    path: `test-results/demo/${String(shot).padStart(2, "0")}-${name}.png`,
    fullPage: true,
  })
}

test("learner demo: read → finish → quiz → the platform remembers", async ({ page }, testInfo) => {
  const email = `demo-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId, exercises } = await findQuizLesson(token)
  const guard = attachRuntimeGuard(page)

  // ── 1. A learner arrives ────────────────────────────────────────────────
  await loginAsLearner(page, email)
  await page.waitForLoadState("networkidle")
  await capture(page, "dashboard-cold-start")

  // ── 2. Opening a lesson is the first act: unread → reading ──────────────
  await page.goto(`/learn/lessons/${lessonId}`)
  await page.waitForLoadState("networkidle")
  await capture(page, "lesson-open")

  // ── 2b. The checkpoint: an inline invitation, answered in a focus layer ─
  const trigger = page.getByRole("button", { name: /take the quick check/i }).first()
  if (await trigger.count()) {
    await trigger.scrollIntoViewIfNeeded()
    const scrollBefore = await page.evaluate(() => window.scrollY)
    await capture(page, "checkpoint-inline-trigger")

    await trigger.click()
    const overlay = page.getByRole("dialog", { name: /quick check/i })
    await expect(overlay, "the checkpoint opens in a focus layer").toBeVisible()
    // The lesson must still be THERE behind the blur — a focus layer, not a
    // takeover (owner ruling): its title stays in the DOM and painted.
    await expect(page.locator("h1").first()).toBeVisible()
    await capture(page, "checkpoint-focus-layer")

    await page.getByRole("button", { name: /keep reading|back to the lesson/i }).last().click()
    await expect(overlay).toBeHidden()
    // Scroll position is sacred: closing returns to the exact same pixel.
    expect(
      Math.abs((await page.evaluate(() => window.scrollY)) - scrollBefore),
      "closing the checkpoint must not move the reading position",
    ).toBeLessThanOrEqual(2)
    await capture(page, "checkpoint-closed-same-paragraph")
  }

  // ── 3. The learner TELLS us they finished reading (never tracked) ───────
  const finish = page.getByRole("button", { name: /finish reading/i })
  await finish.scrollIntoViewIfNeeded()
  await expect(finish, "the finish-reading act must be reachable").toBeVisible()
  await capture(page, "finish-reading-control")
  await finish.click()
  await expect(page.getByText(/reading complete/i)).toBeVisible({ timeout: 15_000 })
  await capture(page, "reading-complete-and-invited-onward")

  // ── 4. The quiz ─────────────────────────────────────────────────────────
  // Seed every question BUT the last one first, then open the workspace: the
  // page hydrates them as already-answered (which is itself worth seeing), and
  // the only question left to answer is the one that will cross the ladder.
  for (const ex of exercises.slice(0, -1)) {
    await fetch(`${API}/progress/exercises/${ex.id}/attempt`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ is_correct: true, answer: ex.answer, lesson_id: lessonId }),
    })
  }

  await page.goto(`/practice/${lessonId}`)
  await page.waitForLoadState("networkidle")
  await capture(page, "practice-quiz")

  // ── 4b. THE FINISH MOMENT: answer the last graded question in the UI, and
  //        the ladder crossing into quiz_done opens it (never a page guess) ──
  // One is answered through the interface so the crossing fires the way it does
  // for a learner; the rest are seeded above.
  // Every other question is already answered, so the only ENABLED option buttons
  // belong to the last one. Answer it WRONG on purpose: the review walk is the
  // half of the finish moment worth demonstrating, and options are shuffled, so
  // "click the first option" would exercise it only by luck.
  const correctText = exercises[exercises.length - 1].answer.trim()
  const options = page.locator("li > button:not([disabled])")
  const optionCount = await options.count()
  let option = null
  for (let i = 0; i < optionCount; i++) {
    const text = (await options.nth(i).innerText()).trim()
    if (correctText && !text.includes(correctText)) { option = options.nth(i); break }
  }
  if (option) {
    await option.scrollIntoViewIfNeeded()
    await option.click()
    const finish = page.getByRole("dialog", { name: /quiz complete/i })
    await expect(finish, "finishing the quiz must be an event, not a pill flip").toBeVisible({
      timeout: 20_000,
    })
    await capture(page, "FINISH-moment-result")

    // ONE MOMENT, ONE TEACHER: while the layer teaches, the quiz list behind it
    // must not teach the same thing. Two explanations at once reads as two
    // voices — the same defect as the dashboard's competing CTAs.
    expect(
      await page.getByText(/let's look at what tripped you/i).count(),
      "the quiz list must not teach while the finish layer is teaching",
    ).toBe(0)

    // The review walk IS the review act — present only when something slipped.
    const reviewNext = finish.getByRole("button", { name: /next|that's all of them/i })
    while (await reviewNext.count()) {
      await capture(page, "finish-review-walk")
      await reviewNext.click()
      if (!(await reviewNext.count())) break
    }

    // Completion breathes: the next step appears only after the moment lands.
    // Any of the journey-flavoured breath lines (lucy-voice FINISH.breaths).
    await expect(
      finish.getByText(/one less thing|leave that behind|carry this forward/i),
    ).toBeVisible()
    await capture(page, "finish-breath-before-the-next-step")

    // Completion breathes: the next step must NOT be there yet…
    const cta = finish.getByRole("button", { name: /prove it in code|^continue$|back to the lesson/i })
    expect(await cta.count(), "the next step must not pre-empt the breath").toBe(0)
    // …and must arrive on its own shortly after.
    await expect(cta, "exactly one next step, after the breath").toBeVisible({ timeout: 10_000 })
    expect(await cta.count(), "exactly ONE next step, never a menu").toBe(1)
    await capture(page, "finish-one-next-step")

    // The rhythm has to CONTINUE — a next step that goes nowhere is the dead end
    // this whole slice exists to remove.
    await cta.click()
    await page.waitForLoadState("networkidle")
    await expect(page.getByRole("dialog", { name: /quiz complete/i })).toBeHidden()
    await capture(page, "after-the-next-step")
  }

  // ── 5. THE POINT: come back to the quiz, and the work is still there ────
  // A genuine revisit (the CTA has taken us onward by now), which is exactly the
  // promise: leave, return, and the platform still knows what you answered.
  await page.goto(`/practice/${lessonId}`)
  await page.waitForLoadState("networkidle")
  await expect(
    page.getByText(/you got this|you missed this/i).first(),
    "after a reload the quiz must show what the learner answered — not a blank slate",
  ).toBeVisible({ timeout: 20_000 })
  await expect(page.getByRole("button", { name: /answer again/i }).first()).toBeVisible()
  await capture(page, "AFTER-reload-the-platform-remembers")

  // ── 6. Every surface tells the same story ───────────────────────────────
  await page.goto("/dashboard")
  await page.waitForLoadState("networkidle")
  await capture(page, "dashboard-reflects-the-same-state")

  // ── 7. RESUME CONTINUITY: the Continue card restores CONTEXT, not state ──
  // Where we stopped · why it's next · continue — and, per the owner's ruling,
  // driven purely by ladder state, so it reads the same 15 minutes or 5 days
  // later. Absence is never mentioned: no greeting, no day count (C1/C2/C9).
  const resumeCard = page.getByText(
    /stopped partway through the reading|checkpoint is waiting|worth another look|proving it in code|ready for what's next/i,
  )
  if (await resumeCard.count()) {
    await expect(resumeCard.first(), "the card must say WHERE we stopped").toBeVisible()
    await capture(page, "RESUME-where-we-stopped")
  }
  expect(
    await page.getByText(/welcome back|missed you|where have you been|days? away/i).count(),
    "absence is never Lucy's topic — no greeting, no day counts",
  ).toBe(0)

  guard.assertNoPageErrors("learner demo")
})
