/*
 * Praxis924 — THE LEARNER STORY: onboarding and Journey Authority in ONE flow.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Owner's gate before the onboarding freeze: new account → ready dashboard → first lesson
 * → the Authority's act. Each foundation is already verified alone; this asks the question
 * neither can answer by itself — **do they hand over to each other correctly?**
 *
 * The seam is precise, and it is where an integration bug would live: onboarding's last
 * output (a learner with a track and a roadmap) is the Authority's first input. Get that
 * handover wrong and both subsystems still pass their own suites while the product is
 * broken for every new learner — which is the only kind of bug neither suite can see.
 */
import { test, expect, Page } from "@playwright/test"

import { assertRunningBuild, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"

test.beforeAll(async () => {
  await assertRunningBuild()
})

async function registerRaw(email: string): Promise<string> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD, full_name: "Story Learner" }),
  })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  return (await auth.json()).access_token
}

async function profile(token: string) {
  const r = await fetch(`${API}/users/me`, { headers: { Authorization: `Bearer ${token}` } })
  return r.json()
}

async function globalAct(token: string): Promise<string> {
  const r = await fetch(`${API}/learner/resume`, { headers: { Authorization: `Bearer ${token}` } })
  return (await r.json()).next_action?.act
}

async function loginThroughUI(page: Page, email: string) {
  await page.goto("/login")
  const emailField = page.locator('input[type="email"]')
  const passwordField = page.locator('input[type="password"]')

  // Fill, then PROVE the value stuck. `fill()` can land before React hydrates, and the
  // controlled input then mounts with its own empty state and silently discards what was
  // typed — the form submits blank, login fails, and the failure surfaces 30s later as a
  // navigation timeout that looks nothing like its cause. A real learner types seconds
  // after hydration, so this is a harness race, not a product defect; asserting the value
  // is what keeps that distinction honest, because a genuine "input won't accept text" bug
  // fails here instead of masquerading as a redirect problem.
  await expect(emailField).toBeVisible({ timeout: 30_000 })

  // BOTH fields are re-filled inside the retry, and that is the whole point. Filling them
  // once and retrying only the click submitted a blank password on the mobile project:
  // hydration re-rendered the controlled inputs and cleared what had been typed, the email
  // happened to sit inside its own retry and recovered, the password did not — so every
  // subsequent attempt posted credentials that could not work, and 12 retries produced 12
  // identical failures that looked like a hydration problem rather than an empty field.
  //
  // Submission is also the only honest readiness signal here: a held value does NOT prove
  // the page is interactive. On mobile the inputs kept their text while React had not yet
  // attached the form's submit handler, and the click — even a programmatic
  // `form.requestSubmit()` — produced no request at all.
  await expect(async () => {
    await emailField.fill(email)
    await passwordField.fill(WALK_PASSWORD)
    await expect(emailField).toHaveValue(email, { timeout: 1_000 })
    await expect(passwordField).toHaveValue(WALK_PASSWORD, { timeout: 1_000 })
    await page.locator('button[type="submit"]').click()
    await expect(page).not.toHaveURL(/\/login/, { timeout: 5_000 })
  }).toPass({ timeout: 90_000 })
}

test("the learner story: new account → onboarding → dashboard → the Authority agrees", async ({ page }, testInfo) => {
  test.setTimeout(240_000)
  const email = `story-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  // ── 1. A brand-new account has told us nothing ──────────────────────────────
  expect((await profile(token)).onboarding_state?.state).toBe("not_started")

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })
  const intro = page.getByRole("button", { name: /let's begin/i }).first()
  if (await intro.count()) await intro.click()

  // ── 2. ONE answer, and it is already durable ────────────────────────────────
  // The single most important behavioural change in this arc: the learner made a
  // decision, and the product keeps it even if they never come back.
  await page.getByRole("button", { name: /interview preparation/i }).first().click()
  await expect
    .poll(async () => (await profile(token)).goal, { timeout: 20_000 })
    .toBe("interview_prep")
  expect(
    (await profile(token)).onboarding_state?.state,
    "one answer means in_progress — never 'not_started', which would be the product " +
      "forgetting a decision the learner made",
  ).toBe("in_progress")

  // WRITE → READ: the value persisted is the value readable, with no client cache in
  // between. Pinned explicitly because today it holds via the PATCH response, and the
  // first optimistic update someone adds would quietly break it.
  const reread = await profile(token)
  expect(reread.goal, "what was written is what is read back").toBe("interview_prep")

  // ── 3. Finish the remaining answers ─────────────────────────────────────────
  await page.getByRole("button", { name: /^continue$/i }).first().click()
  const track = page.locator("button").filter({ hasText: /python|javascript/i }).first()
  await expect(track).toBeVisible({ timeout: 30_000 })
  const chosenTrackName = (await track.innerText()).trim().split("\n")[0].trim()
  await track.click()
  await page.getByRole("button", { name: /^continue$/i }).first().click()

  await page.getByRole("button", { name: /^fresher$/i }).first().click()
  await page.getByRole("button", { name: /^continue$/i }).first().click()

  await page.getByRole("button", { name: /4–6 hrs|4-6 hrs/i }).first().click()
  await page.getByRole("button", { name: /^done$/i }).first().click()

  // ── 4. Completion is HONEST — the celebration waits for the artifact ────────
  // `ready` is the server's verdict that a roadmap EXISTS. A 200 from generate() is a
  // different claim, and the old code celebrated on it.
  //
  // Asserted as an INVARIANT, not as a branch on a sampled state. Branching read the
  // server once and then checked the screen — but roadmap generation finishes on its own
  // schedule, so a learner legitimately sitting at `awaiting_roadmap` when the sample was
  // taken had reached `ready` by the time the screen rendered, and the test failed the
  // product for being correct slightly later than it looked. The rule has a direction:
  //
  //     the celebration may appear ONLY IF the server says `ready`.
  //
  // Checking the celebration against the state AT THAT MOMENT tests exactly that, and the
  // reverse case (a roadmap that never arrives) is a real outcome here rather than a test
  // problem — generation is LLM-quota dependent (backlog 0b).
  const celebration = page.getByRole("button", { name: /start learning/i }).first()
  const honestFailure = page.getByText(/couldn't finish building your plan/i).first()

  await expect
    .poll(async () => (await profile(token)).onboarding_state?.state, { timeout: 120_000 })
    .toMatch(/ready|awaiting_roadmap/)
  await expect(celebration.or(honestFailure), "completion resolves to one of two screens")
    .toBeVisible({ timeout: 60_000 })

  if (await celebration.isVisible()) {
    expect(
      (await profile(token)).onboarding_state?.state,
      "the product celebrated — so the roadmap it is celebrating must actually exist",
    ).toBe("ready")
  } else {
    await expect(honestFailure, "without a roadmap the product says so").toBeVisible()
    await expect(page.getByText(/now i know where to start/i)).toHaveCount(0)
  }

  // ── 5. THE SEAM — onboarding's output is the Authority's input ──────────────
  const act = await globalAct(token)
  expect(
    act,
    "a learner WITH a track must never be told to start a track — that would mean " +
      "onboarding's result never reached the Authority",
  ).not.toBe("start_track")

  await page.goto("/dashboard")
  const primary = page.locator("[data-journey-primary]").first()
  await expect(primary, "the dashboard shows exactly one primary act").toBeVisible({ timeout: 30_000 })
  expect(
    await primary.getAttribute("data-journey-act"),
    "and it is the act the Authority named — one authority, one screen, one answer",
  ).toBe(act)

  // ── 6. THE ACTUAL INTEGRATION PROOF (owner, 2026-08-02) ─────────────────────
  // Reaching a non-`start_track` act only proves SOMETHING was recommended. This proves
  // the recommendation came from what the learner ACTUALLY chose: pick Python and be sent
  // to Python, not to JavaScript. A handover can be wired and still be wrong, and this is
  // the assertion that catches that — the difference between "the pipe is connected" and
  // "the right thing came through it".
  const resume = await (await fetch(`${API}/learner/resume`, {
    headers: { Authorization: `Bearer ${token}` },
  })).json()
  const recommendedTech = resume?.current_lesson?.technology?.name ?? null

  if (recommendedTech) {
    expect(
      recommendedTech.toLowerCase(),
      `the learner chose "${chosenTrackName}" and the journey must start THERE — ` +
        `being sent to "${recommendedTech}" would mean onboarding's answer reached the ` +
        `Authority in name only`,
    ).toBe(chosenTrackName.toLowerCase())
  } else {
    // No lesson to point at (an empty track). That is a content gap, not an integration
    // failure — but the act must then be honest about it rather than naming a lesson.
    expect(["all_caught_up", "start_track", "next_path"]).toContain(act)
  }
})

test("the other end of the seam: no track ⇒ the dashboard invites, never blanks", async ({ page }, testInfo) => {
  test.setTimeout(120_000)
  const email = `story-blank-${testInfo.project.name}-${Date.now()}@example.com`
  const token = await registerRaw(email)

  await loginThroughUI(page, email)
  await page.waitForURL(/\/onboarding/, { timeout: 30_000, waitUntil: "commit" })

  // R1 — a real exit. The learner is not refusing; they are not answering yet.
  const explore = page.getByRole("button", { name: /explore first/i }).first()
  await expect(explore, "the intro offers a real way out (R1)").toBeVisible({ timeout: 30_000 })
  await explore.click()
  await page.waitForURL(/\/dashboard/, { timeout: 30_000, waitUntil: "commit" })

  expect(await globalAct(token), "no track ⇒ the Authority says start_track").toBe("start_track")
  await expect(
    page.locator("[data-journey-primary]").first(),
    "and the dashboard RENDERS it — this returned `null` before, so the one screen meant " +
      "to say what matters today said nothing at all",
  ).toBeVisible({ timeout: 30_000 })

  // Q2 — leaving records nothing. A non-event is never made durable.
  expect((await profile(token)).onboarding_state?.state).toBe("not_started")
})

/**
 * THE MATRIX (owner, 2026-08-02) — one story proves the pipe works for ONE track. This
 * proves the mapping is not hardcoded.
 *
 * A single-track test passes just as happily if the recommendation is wired to a constant.
 * Running every track that actually has content, and asserting each learner is sent to
 * THEIR OWN track, is what rules that out.
 *
 * Tracks are DISCOVERED from the content, never listed here. A hardcoded expectation table
 * would itself be the thing under suspicion, and it would rot the first time the
 * curriculum changed.
 */
test("the matrix: every track recommends its own content, and no track recommends start_track", async ({ }, testInfo) => {
  test.setTimeout(300_000)

  const techs: { slug: string; name: string }[] = await (await fetch(`${API}/content/technologies`)).json()

  // Only technologies that actually have a published lesson can be recommended one; the
  // rest are a CONTENT gap, not an integration failure, and are reported rather than failed.
  const withContent: { slug: string; name: string }[] = []
  const withoutContent: string[] = []
  for (const t of techs) {
    const tree = await (await fetch(`${API}/content/technologies/${t.slug}/domains`)).json()
    const paths = (tree?.domains ?? []).flatMap((d: { paths?: unknown[]; children?: unknown[] }) =>
      [...(d.paths ?? []), ...((d.children ?? []) as { paths?: unknown[] }[]).flatMap((c) => c.paths ?? [])],
    ) as { id: string }[]
    let found = false
    for (const p of paths) {
      const items = await (await fetch(`${API}/content/frameworks/${p.id}/items`)).json()
      if (Array.isArray(items) && items.length) { found = true; break }
    }
    if (found) withContent.push(t)
    else withoutContent.push(t.slug)
  }

  expect(withContent.length, "the matrix needs at least two tracks with content to be meaningful")
    .toBeGreaterThan(1)
  if (withoutContent.length) {
    // Reported, never silently skipped — a shrinking matrix must be visible.
    console.log(`matrix: skipped tracks with no published content: ${withoutContent.join(", ")}`)
  }

  for (const t of withContent) {
    const email = `matrix-${t.slug}-${testInfo.project.name}-${Date.now()}@example.com`
    const token = await registerRaw(email)

    // Onboard through the API: the UI path is already proved by the learner story, and
    // this check is about the MAPPING, not the screens.
    await fetch(`${API}/users/me`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        goal: "interview_prep", learning_track: t.slug,
        experience_level: "fresher", weekly_commitment: "4_6_hrs",
        onboarding_completed: true,
      }),
    })

    const resume = await (await fetch(`${API}/learner/resume`, {
      headers: { Authorization: `Bearer ${token}` },
    })).json()

    expect(
      resume.next_action?.act,
      `${t.name}: a learner WITH a track must never be told to start one`,
    ).not.toBe("start_track")

    const got = resume?.current_lesson?.technology?.name
    if (got) {
      expect(
        got.toLowerCase(),
        `${t.name}: the journey must start in the learner's OWN track — being sent to ` +
          `"${got}" is the failure a single-track test cannot see`,
      ).toBe(t.name.toLowerCase())
    }
  }
})
