/*
 * Praxis924 — Dashboard IA acceptance probes (contract D1–D7).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * L2 acceptance (Dashboard IA freeze 2026-08-03, tag dashboard-ia). Requires
 * EXPECTED_GIT_COMMIT matching /health (assertRunningBuild).
 *
 * Success criteria (all must PASS):
 *   1. Primary CTA count == 1
 *   2. CTA owner == Journey Authority consumer
 *   3. Other sections contextual, not directive
 *   4. Lucy never invents a destination
 *   5. F4: no-heartbeat mid-ladder still continues practice
 */
import { test, expect, type Page } from "@playwright/test"

import {
  assertRunningBuild,
  loginAsLearner,
  learnerEmail,
  WALK_PASSWORD,
} from "./support/learner"
import { findQuizLesson } from "./support/content"

test.beforeAll(async () => {
  await assertRunningBuild()
})

const API = process.env.API_URL || "http://localhost:8000/api/v1"

type CtaRow = {
  text: string
  top: number
  aboveFold: boolean
  isJourney: boolean
  act: string | null
  href: string | null
  inLucyHost: boolean
  looksPrimary: boolean
  tag: string
}

async function authToken(email: string): Promise<string> {
  const r = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  if (!r.ok) throw new Error(`auth failed for ${email}: ${r.status}`)
  return (await r.json()).access_token
}

async function resumeAct(token: string): Promise<{ act: string; lesson_id: string | null }> {
  const r = await fetch(`${API}/learner/resume`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!r.ok) throw new Error(`resume failed: ${r.status}`)
  const body = await r.json()
  return {
    act: body.next_action?.act ?? "MISSING",
    lesson_id: body.next_action?.lesson_id ?? body.current_lesson?.lesson?.id ?? null,
  }
}

async function makeOnboardedLearner(email: string, track = "python"): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Dashboard IA Runtime" }),
  })
  if (!reg.ok && reg.status !== 400) {
    const body = await reg.text()
    throw new Error(`register failed: ${reg.status} ${body}`)
  }
  const token = await authToken(email)
  await fetch(`${API}/users/me`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({
      goal: "runtime",
      learning_track: track,
      focus_areas: "runtime",
      onboarding_completed: true,
    }),
  })
  return token
}

async function post(token: string, path: string, body?: unknown) {
  const r = await fetch(`${API}${path}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  if (!r.ok) throw new Error(`POST ${path} → ${r.status}`)
  return r.json().catch(() => null)
}

async function inventory(page: Page): Promise<CtaRow[]> {
  return page.evaluate(() => {
    const directive =
      /continue|start|browse|explore|take (the )?quiz|finish|practice|next lesson|resume|gather some evidence|curriculum|library|roadmap/i
    const vh = window.innerHeight
    const lucyHost = document.querySelector("[data-testid='lucy-host']")
    return Array.from(document.querySelectorAll<HTMLElement>("button, a[href]"))
      .map((el) => {
        const r = el.getBoundingClientRect()
        if (r.width <= 0 || r.height <= 0) return null
        const text = (el.innerText || el.getAttribute("aria-label") || "")
          .trim()
          .replace(/\s+/g, " ")
          .slice(0, 80)
        if (text.length < 2) return null
        const cls = typeof el.className === "string" ? el.className : ""
        const isJourney =
          el.hasAttribute("data-journey-primary") ||
          !!el.closest("[data-journey-primary]")
        const looksLoud = /bg-primary|primary-container/.test(cls)
        const directiveHit = directive.test(text)
        if (!isJourney && !looksLoud && !directiveHit) return null
        return {
          text,
          top: Math.round(r.top + window.scrollY),
          aboveFold: r.top >= 0 && r.top < vh,
          isJourney,
          act:
            el.getAttribute("data-journey-act") ||
            el.closest("[data-journey-act]")?.getAttribute("data-journey-act") ||
            null,
          href: el.getAttribute("href"),
          inLucyHost: !!(lucyHost && lucyHost.contains(el)),
          looksPrimary: isJourney || looksLoud,
          tag: el.tagName.toLowerCase(),
        }
      })
      .filter((c): c is CtaRow => c !== null)
  })
}

function lucyInventedDestinations(rows: CtaRow[]): CtaRow[] {
  return rows.filter((c) => {
    if (!c.inLucyHost || c.isJourney) return false
    const t = c.text.toLowerCase()
    const h = (c.href || "").toLowerCase()
    if (/ask lucy|talk to lucy|chat with/i.test(t) || h.includes("/chat")) return false
    return (
      /browse|curriculum|library|explore|roadmap|practice|continue|start learning/i.test(t) ||
      /\/learn|\/practice|\/roadmap/.test(h)
    )
  })
}

async function probeDashboard(
  page: Page,
  email: string,
  expectedAct: string | RegExp,
  name: string,
) {
  const token = await authToken(email)
  const { act: authorityAct } = await resumeAct(token)

  await loginAsLearner(page, email)
  await page.goto("/dashboard")
  await page.locator("h1").first().waitFor({ timeout: 60_000 })
  await Promise.race([
    page.locator("[data-journey-primary]").first().waitFor({ state: "visible", timeout: 60_000 }),
    page.getByText(/you.?re all caught up/i).first().waitFor({ state: "visible", timeout: 60_000 }),
  ]).catch(() => undefined)
  await page.waitForTimeout(500)

  const journeyMarks = page.locator("[data-journey-primary]")
  const journeyPrimaryCount = await journeyMarks.count()
  const journeyActOnScreen =
    journeyPrimaryCount > 0
      ? await journeyMarks.first().getAttribute("data-journey-act")
      : null

  const rows = await inventory(page)
  const journeyCta = rows.find((c) => c.isJourney)
  const competingAboveFold = rows.filter(
    (c) =>
      !c.isJourney &&
      c.aboveFold &&
      c.looksPrimary &&
      !/^(Dashboard|Learn|Roadmap|Progress|Messages|Chat|Admin|Log out|Ask Lucy)/i.test(c.text),
  )
  const lucyInventions = lucyInventedDestinations(rows)

  const actOk =
    typeof expectedAct === "string"
      ? authorityAct === expectedAct
      : expectedAct.test(authorityAct)

  const report = [
    `SCENARIO            : ${name}`,
    `Authority act (API) : ${authorityAct}`,
    `journey-primary DOM : count=${journeyPrimaryCount} act=${journeyActOnScreen ?? "NONE"}`,
    `journey CTA above fold? : ${journeyCta?.aboveFold ?? "n/a"} y=${journeyCta?.top ?? "n/a"}`,
    `competing above fold: ${competingAboveFold.length}`,
    `Lucy invented dests : ${lucyInventions.length}`,
  ].join("\n")
  console.log(`\n${report}\n`)
  await test.info().attach(`runtime-${name}.txt`, { body: report, contentType: "text/plain" })

  expect(actOk, `${name}: Authority act should be ${expectedAct}, got ${authorityAct}`).toBe(true)
  expect(journeyPrimaryCount, `${name}: exactly one primary CTA`).toBe(1)
  expect(journeyActOnScreen, `${name}: primary act matches Authority`).toBe(authorityAct)
  expect(lucyInventions, `${name}: Lucy never invents a destination`).toHaveLength(0)
  expect(competingAboveFold, `${name}: no competing primary above the fold`).toHaveLength(0)
  if (journeyCta) {
    expect(journeyCta.aboveFold, `${name}: primary must be above the fold (D5)`).toBe(true)
  }

  return { authorityAct, journeyPrimaryCount, journeyActOnScreen }
}

test("runtime 1: fresh learner", async ({ page }) => {
  test.setTimeout(180_000)
  await probeDashboard(page, learnerEmail("python"), /^(read_lesson|start_track)$/, "1-fresh")
})

test("runtime 2: mid-lesson finish_reading", async ({ page }, testInfo) => {
  test.setTimeout(180_000)
  const email = `dia-mid-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeOnboardedLearner(email)
  const { lessonId } = await findQuizLesson(token)
  // Open only — no heartbeat required. Ladder READING + !reading_finished → finish_reading.
  await post(token, `/progress/lessons/${lessonId}/open`)
  expect((await resumeAct(token)).act).toBe("finish_reading")
  await probeDashboard(page, email, "finish_reading", "2-mid-lesson")
})

test("runtime 3: quiz pending take_quiz", async ({ page }, testInfo) => {
  test.setTimeout(180_000)
  const email = `dia-quiz-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeOnboardedLearner(email)
  const { lessonId } = await findQuizLesson(token)
  await post(token, `/progress/lessons/${lessonId}/open`)
  await post(token, `/progress/lessons/${lessonId}/finish-reading`)
  expect((await resumeAct(token)).act).toBe("take_quiz")
  await probeDashboard(page, email, "take_quiz", "3-quiz-pending")
})

test("runtime 3b: review answers", async ({ page }, testInfo) => {
  test.setTimeout(180_000)
  const email = `dia-review-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeOnboardedLearner(email)
  const { lessonId, exercises } = await findQuizLesson(token)
  await post(token, `/progress/lessons/${lessonId}/open`)
  await post(token, `/progress/lessons/${lessonId}/finish-reading`)
  for (const ex of exercises) {
    await post(token, `/progress/exercises/${ex.id}/attempt`, {
      is_correct: false,
      answer: "deliberately wrong",
      lesson_id: lessonId,
    })
  }
  expect((await resumeAct(token)).act).toBe("review_answers")
  await probeDashboard(page, email, "review_answers", "3b-review")
})

test("runtime 4: practice pending — global continue_practice (D1)", async ({ page }, testInfo) => {
  test.setTimeout(180_000)
  const email = `dia-practice-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeOnboardedLearner(email)
  const { lessonId, exercises } = await findQuizLesson(token)
  await post(token, `/progress/lessons/${lessonId}/open`)
  await post(token, `/progress/lessons/${lessonId}/finish-reading`)
  for (const ex of exercises) {
    await post(token, `/progress/exercises/${ex.id}/attempt`, {
      is_correct: false,
      answer: "deliberately wrong",
      lesson_id: lessonId,
    })
  }
  await post(token, `/progress/lessons/${lessonId}/quiz-review-complete`)
  const global = await resumeAct(token)
  expect(global.act, "D1: global Resume must name continue_practice").toBe("continue_practice")

  try {
    await fetch(process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:3000/login", {
      method: "HEAD",
      signal: AbortSignal.timeout(3000),
    })
  } catch {
    test.skip(true, "frontend down — API D1 pin already asserted")
    return
  }
  await probeDashboard(page, email, "continue_practice", "4-practice-pending")
})

test("runtime 5: all_caught_up → Continue your learning → /roadmap (not library)", async ({ page }) => {
  test.setTimeout(180_000)
  const { authorityAct } = await probeDashboard(
    page,
    learnerEmail("done"),
    /^(all_caught_up|next_path)$/,
    "5-completed",
  )
  if (authorityAct === "all_caught_up") {
    const primary = page.locator("[data-journey-primary]").first()
    await expect(primary).toHaveAttribute("href", "/roadmap")
    await expect(primary).toContainText(/Continue your learning/i)
    // Explore-first pin: terminal browse is structural (Roadmap), never /learn library.
    const href = await primary.getAttribute("href")
    expect(href, "explore-first must not dump into the library").not.toMatch(/\/learn/)
  }
})

test("runtime 5b: explore-first onboarding skip stays voice-only on dashboard after track", async ({
  page,
}, testInfo) => {
  // Owner matrix "Explore first": after choosing a track (even via explore-first skip
  // upstream), Dashboard still shows exactly one Authority primary — never a second
  // "explore curriculum" directive from Lucy or a library CTA.
  test.setTimeout(180_000)
  const email = `dia-explore-${testInfo.project.name}-${Date.now()}@example.com`
  await makeOnboardedLearner(email, "python")
  await probeDashboard(page, email, /^(read_lesson|start_track)$/, "5b-explore-first")
})

test("runtime 6: no-heartbeat reopen still continue_practice (F4)", async ({ page }, testInfo) => {
  test.setTimeout(180_000)
  const email = `dia-nohb-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await makeOnboardedLearner(email)
  const { lessonId, exercises } = await findQuizLesson(token)
  await post(token, `/progress/lessons/${lessonId}/open`)
  await post(token, `/progress/lessons/${lessonId}/finish-reading`)
  for (const ex of exercises) {
    await post(token, `/progress/exercises/${ex.id}/attempt`, {
      is_correct: false,
      answer: "deliberately wrong",
      lesson_id: lessonId,
    })
  }
  await post(token, `/progress/lessons/${lessonId}/quiz-review-complete`)
  // Explicit: no activity heartbeat was ever posted.
  expect((await resumeAct(token)).act).toBe("continue_practice")
  await probeDashboard(page, email, "continue_practice", "6-no-heartbeat")
})

test("runtime 7: refresh keeps the same primary act", async ({ page }) => {
  test.setTimeout(180_000)
  await loginAsLearner(page, learnerEmail("fastapi"))
  await page.goto("/dashboard")
  await page.locator("[data-journey-primary]").first().waitFor({ timeout: 60_000 })
  const before = await page.locator("[data-journey-primary]").first().getAttribute("data-journey-act")
  await page.reload()
  await page.locator("[data-journey-primary]").first().waitFor({ timeout: 60_000 })
  const after = await page.locator("[data-journey-primary]").first().getAttribute("data-journey-act")
  expect(after, "refresh must not invent a different act").toBe(before)
  await expect(page.locator("[data-journey-primary]")).toHaveCount(1)
})

test("runtime 8: second tab agrees with the first", async ({ page, context }) => {
  test.setTimeout(180_000)
  await loginAsLearner(page, learnerEmail("python"))
  await page.goto("/dashboard")
  await page.locator("[data-journey-primary]").first().waitFor({ timeout: 60_000 })
  const actA = await page.locator("[data-journey-primary]").first().getAttribute("data-journey-act")

  const tabB = await context.newPage()
  await tabB.goto("/dashboard")
  await tabB.locator("[data-journey-primary]").first().waitFor({ timeout: 60_000 })
  const actB = await tabB.locator("[data-journey-primary]").first().getAttribute("data-journey-act")
  expect(actB, "second tab must show the same Authority act").toBe(actA)
  await expect(tabB.locator("[data-journey-primary]")).toHaveCount(1)
  await tabB.close()
})
