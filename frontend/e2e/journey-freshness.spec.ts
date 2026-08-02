/*
 * Praxis924 — Slice 3: FRESHNESS. Does every surface show the act that is true NOW?
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Slice 2 proved the Authority answers correctly. This asks a different question: after
 * the learner DOES something, does every other screen catch up — and if not, WHERE does
 * it get stuck?
 *
 * WHY A TIMELINE (owner, 2026-08-02): a stale-state failure that only reports
 * "expected continue_practice, got take_quiz" tells you nothing about which layer broke.
 * The same symptom is produced by four different causes, and they need four different
 * fixes:
 *
 *   T1 backend answer      — the API itself returned the old act        → derivation bug
 *   T2 request made?       — navigating fired NO request at all         → cache / no invalidation
 *   T3 response received   — a request fired and came back stale        → server or HTTP cache
 *   T4 rendered act        — response was fresh, screen shows the old   → rendering / state bug
 *
 * So every check records the beats and prints them on failure. `requestFired` is the
 * decisive one: it separates "nobody asked" from "the answer was wrong", and no amount
 * of reasoning about React can substitute for observing it.
 */
import { test, expect, Page } from "@playwright/test"

import { assertRunningBuild, attachRuntimeGuard, loginAsLearner, WALK_PASSWORD } from "./support/learner"
import { findQuizLesson } from "./support/content"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

/** One observed moment. `detail` carries whatever makes the beat readable. */
type Beat = { ms: number; label: string; detail?: string }

class Timeline {
  private t0 = Date.now()
  private beats: Beat[] = []
  mark(label: string, detail?: string) {
    this.beats.push({ ms: Date.now() - this.t0, label, detail })
  }
  toString() {
    return "\n" + this.beats.map((b) => `  T+${String(b.ms).padStart(5)}ms  ${b.label}${b.detail ? ` — ${b.detail}` : ""}`).join("\n")
  }
}

async function makeLearner(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Freshness Learner" }),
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

/** The Authority's GLOBAL answer — what every surface should be showing. */
async function globalAct(token: string): Promise<string> {
  const r = await fetch(`${API}/learner/resume`, { headers: { Authorization: `Bearer ${token}` } })
  return (await r.json()).next_action?.act
}

/** What the screen is actually showing, by act name rather than by copy. */
async function renderedAct(page: Page): Promise<string | null> {
  const el = page.locator("[data-journey-primary]").first()
  if (!(await el.count())) return null
  return el.getAttribute("data-journey-act")
}

/**
 * Watch for the calls that carry the act. Returns a live counter, so a check can ask the
 * decisive question: did navigating even ASK the server?
 */
function watchActCalls(page: Page, tl?: Timeline) {
  const urls: string[] = []
  let seq = 0
  const carriesAct = (u: string) =>
    u.includes("/learner/state") || u.includes("/learner/resume") || u.includes("/progress/lessons/")
  // Requests and responses are NUMBERED and correlated (owner suggestion, 2026-08-02).
  // Without an id, two overlapping calls — a navigation and a refresh, say — produce two
  // indistinguishable lines, and a stale-response race reads exactly like a slow render.
  // With it, an out-of-order pair (#2 answered before #1, #1's older act winning) is
  // visible on sight instead of being deduced.
  const ids = new WeakMap<object, { id: number; startedAt: number }>()
  page.on("request", (r) => {
    const u = r.url()
    if (!carriesAct(u)) return
    const id = ++seq
    ids.set(r, { id, startedAt: Date.now() })
    const path = u.replace(/^https?:\/\/[^/]+/, "")
    urls.push(path)
    tl?.mark(`  → request #${id}`, path)
  })
  page.on("response", async (res) => {
    const entry = ids.get(res.request())
    if (!entry) return
    let act = ""
    try {
      const body = await res.json()
      act = body?.next_action?.act ?? body?.resume?.next_action?.act ?? ""
    } catch { /* non-JSON or already consumed — the id and status still tell the story */ }
    // Duration comes free once requests are numbered, and it is the difference between
    // "the screen ignored a fast answer" and "the screen rendered before a slow one
    // arrived" — two bugs with the same symptom and different fixes.
    const took = Date.now() - entry.startedAt
    tl?.mark(`  ← response #${entry.id}`, `${res.status()} in ${took}ms${act ? ` act=${act}` : ""}`)
  })
  return { get count() { return urls.length }, urls }
}

test("freshness: an act on the lesson page reaches the dashboard", async ({ page }, testInfo) => {
  test.setTimeout(150_000)
  const tl = new Timeline()
  const email = `fresh-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId } = await findQuizLesson(token)
  attachRuntimeGuard(page)
  const calls = watchActCalls(page, tl)
  await loginAsLearner(page, email)
  tl.mark("logged in")

  await page.goto(`/learn/lessons/${lessonId}`)
  const finish = page.getByRole("button", { name: /finish reading/i })
  await expect(finish).toBeVisible()
  tl.mark("lesson open", `act=${await globalAct(token)}`)

  // ── T0: the learner acts ────────────────────────────────────────────────────
  await finish.click()
  await expect(finish).toBeHidden()
  tl.mark("T0 act performed", "finish-reading clicked")

  // ── T1: the backend's answer. If THIS is stale, nothing downstream matters. ──
  const backendAct = await globalAct(token)
  tl.mark("T1 backend answer", `global act = ${backendAct}`)
  expect(backendAct, `the act must advance after the act is recorded${tl}`).toBe("take_quiz")

  // ── T2/T3: navigate, and watch whether the app even asks ────────────────────
  await page.goto("/dashboard")
  await expect(page.locator("[data-journey-primary]").first()).toBeVisible()
  tl.mark("T2 dashboard navigated", `${calls.count} act-carrying request(s): ${calls.urls.join(", ") || "NONE"}`)

  // ── T4: what the screen shows ───────────────────────────────────────────────
  const shown = await renderedAct(page)
  tl.mark("T4 dashboard rendered", `act = ${shown}`)

  expect(
    shown,
    `the dashboard must show the act that is true NOW.\n` +
      `If T2 shows NONE, nothing asked the server — that is invalidation/cache, not derivation.\n` +
      `If T2 shows a request and T1 was correct, the answer arrived and the screen ignored it.${tl}`,
  ).toBe(backendAct)
})

test("freshness: a reload shows the same act, and going back does not resurrect the old one", async ({ page }, testInfo) => {
  test.setTimeout(150_000)
  const tl = new Timeline()
  const email = `fresh-back-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId } = await findQuizLesson(token)
  attachRuntimeGuard(page)
  watchActCalls(page, tl)
  await loginAsLearner(page, email)

  await page.goto(`/learn/lessons/${lessonId}`)
  const finish = page.getByRole("button", { name: /finish reading/i })
  await expect(finish).toBeVisible()
  const before = await renderedAct(page)
  tl.mark("lesson rendered", `act = ${before}`)

  await finish.click()
  await expect(finish).toBeHidden()
  tl.mark("act performed")

  // Refresh → same answer. A different act after a reload means one of the two paths
  // (in-memory update vs cold read) is lying.
  await page.reload()
  await expect(page.locator("[data-journey-primary]").first()).toBeVisible()
  const afterReload = await renderedAct(page)
  tl.mark("after reload", `act = ${afterReload}`)
  expect(afterReload, `a reload must not change the act${tl}`).toBe(await globalAct(token))

  // Browser back → the previous page must not restore a pre-act snapshot. bfcache and
  // the router cache both make this genuinely possible, which is why it is observed
  // rather than reasoned about.
  await page.goto("/dashboard")
  await expect(page.locator("[data-journey-primary]").first()).toBeVisible()
  tl.mark("navigated to dashboard")
  await page.goBack()
  await expect(page.locator("[data-journey-primary]").first()).toBeVisible()
  const afterBack = await renderedAct(page)
  tl.mark("after back", `act = ${afterBack}`)

  expect(
    afterBack,
    `going back must not resurrect the act from before the learner acted (${before})${tl}`,
  ).not.toBe(before)
})

test("freshness: a second tab sees the act after the first tab acts", async ({ browser }, testInfo) => {
  test.setTimeout(150_000)
  const tl = new Timeline()
  const email = `fresh-tabs-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId } = await findQuizLesson(token)

  // Two tabs, ONE session — the ordinary way a learner ends up with a stale screen: the
  // dashboard left open in another tab while they work through a lesson.
  const ctx = await browser.newContext()
  const tabA = await ctx.newPage()
  const tabB = await ctx.newPage()
  attachRuntimeGuard(tabA)
  watchActCalls(tabB, tl)
  await loginAsLearner(tabA, email)

  // Tab A opens the lesson FIRST. A learner with no activity at all has no current
  // lesson, so the dashboard legitimately shows no primary control — an earlier version
  // of this check asserted a marker before any activity existed and failed on the
  // product being right.
  await tabA.goto(`/learn/lessons/${lessonId}`)
  const finish = tabA.getByRole("button", { name: /finish reading/i })
  await expect(finish).toBeVisible()
  tl.mark("tab A opened the lesson", `backend act = ${await globalAct(token)}`)

  await tabB.goto("/dashboard")
  // 30s, not the 10s default: a sibling check in this same file took 52.6s on the mobile
  // project under load. The wait is about how slow this machine is, not about how long
  // the product may take — the assertion still fails if the control never appears.
  await expect(tabB.locator("[data-journey-primary]").first()).toBeVisible({ timeout: 30_000 })
  const beforeB = await renderedAct(tabB)
  tl.mark("tab B (dashboard) initial", `act = ${beforeB}`)

  await finish.click()
  await expect(finish).toBeHidden()
  tl.mark("tab A acted", `backend act = ${await globalAct(token)}`)

  // EVENTUAL consistency, not instant: tab B is not expected to update while it sits
  // untouched — no product decision here says it should push. What it MUST NOT do is
  // serve the pre-act answer once the learner returns to it, which is when they look.
  await tabB.bringToFront()
  await tabB.reload()
  await expect(tabB.locator("[data-journey-primary]").first()).toBeVisible({ timeout: 30_000 })
  const afterB = await renderedAct(tabB)
  tl.mark("tab B after return", `act = ${afterB}`)

  expect(
    afterB,
    `a tab returned to must not serve the act from before the other tab acted${tl}`,
  ).toBe(await globalAct(token))
  await ctx.close()
})


test("freshness: quiz progress reaches the roadmap", async ({ page }, testInfo) => {
  test.setTimeout(150_000)
  const tl = new Timeline()
  const email = `fresh-road-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeLearner(email)
  const { lessonId, exercises } = await findQuizLesson(token)
  attachRuntimeGuard(page)
  watchActCalls(page, tl)
  await loginAsLearner(page, email)

  await page.goto(`/learn/lessons/${lessonId}`)
  const finish = page.getByRole("button", { name: /finish reading/i })
  await expect(finish).toBeVisible()
  await finish.click()
  await expect(finish).toBeHidden()

  await page.goto("/roadmap")
  await expect(page.locator("[data-journey-primary]").first()).toBeVisible()
  tl.mark("roadmap before quiz", `act = ${await renderedAct(page)}`)

  // Answer everything through the API, the way slice 2's scenarios do — the point here
  // is the roadmap catching up, not the quiz UI, which slice 2 already covers.
  for (const ex of exercises) {
    await fetch(`${API}/progress/exercises/${ex.id}/attempt`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ is_correct: true, answer: ex.answer, lesson_id: lessonId }),
    })
  }
  const backendAct = await globalAct(token)
  tl.mark("quiz answered", `backend act = ${backendAct}`)

  await page.reload()
  await expect(page.locator("[data-journey-primary]").first()).toBeVisible()
  const shown = await renderedAct(page)
  tl.mark("roadmap after quiz", `act = ${shown}`)

  expect(shown, `the roadmap must show the act that is true now${tl}`).toBe(backendAct)
})
