/*
 * Praxis924 — e2e helpers for the learner walkthrough (login + runtime-error guard).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * These drive the REAL app as a seeded learner. Learners are provisioned out-of-band by
 * `backend/app/scripts/seed_walkthrough_learners.py` (five deterministic progression states);
 * this file only signs them in and watches for runtime breakage.
 */
import { expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
/** Liveness + build identity — NOT under /api/v1. */
const HEALTH = process.env.PLAYWRIGHT_HEALTH_URL ?? "http://localhost:8000/health"

/** Matches seed_walkthrough_learners.py — dev fixture credential, never a real secret. */
export const WALK_PASSWORD = "Walk#Through924"
export const learnerEmail = (handle: string) => `walk-${handle}@praxis924.test`

/**
 * Version gate before acceptance — experiment validity, not a Docker nicety.
 *
 * `localhost:8000` returning 200 only proves *a* service is up. Acceptance is
 * meaningful only when Source → Image → Container → Test is the same commit.
 * Fail before any scenario if the running backend's `/health.git_commit` is
 * missing, `unknown`, or does not match `EXPECTED_GIT_COMMIT`.
 *
 * Prep (PowerShell):
 *   $env:GIT_COMMIT = (git rev-parse --short HEAD)
 *   $env:EXPECTED_GIT_COMMIT = $env:GIT_COMMIT
 *   docker compose up -d --build backend
 *   # then run playwright against the rebuilt stack
 */
export async function assertRunningBuild(): Promise<void> {
  const expected = (process.env.EXPECTED_GIT_COMMIT ?? "").trim()
  if (!expected) {
    throw new Error(
      "EXPECTED_GIT_COMMIT is required before acceptance. " +
        "This is a version-check, not a port-check — set it to the commit you rebuilt " +
        "(git rev-parse --short HEAD) after rebuilding the backend image with the same GIT_COMMIT.",
    )
  }

  let body: { status?: string; git_commit?: string; version?: string }
  try {
    const res = await fetch(HEALTH)
    if (!res.ok) {
      throw new Error(`GET ${HEALTH} failed: ${res.status}`)
    }
    body = await res.json()
  } catch (err) {
    throw new Error(
      `Version gate could not reach ${HEALTH}: ${err instanceof Error ? err.message : err}. ` +
        "Start the stack (and rebuild it) before acceptance.",
    )
  }

  const running = (body.git_commit ?? "").trim()
  if (!running || running === "unknown") {
    throw new Error(
      `Running backend exposes git_commit=${JSON.stringify(running)}. ` +
        "Rebuild with identity baked in: " +
        "GIT_COMMIT=$(git rev-parse --short HEAD) docker compose up -d --build backend",
    )
  }

  const same =
    running === expected ||
    running.startsWith(expected) ||
    expected.startsWith(running)
  if (!same) {
    throw new Error(
      `Running build ${running} !== expected ${expected}. ` +
        "Stale container — you are testing the wrong artifact. " +
        "Rebuild the backend image with GIT_COMMIT matching EXPECTED_GIT_COMMIT, then re-run.",
    )
  }

  await warmFrontend()
}

/**
 * Pay the frontend's cold start BEFORE the first scenario, not inside it.
 *
 * Measured, not assumed: on a container that has just been rebuilt, the first request to
 * `/login` left the form un-hydrated long enough that a `fill()` was discarded when the
 * controlled inputs finally mounted — the credentials vanished, the form never submitted,
 * and it surfaced 30s later as a navigation timeout with nothing in it pointing at the
 * cause. On a warm server the same page holds a typed value in ~90ms.
 *
 * This is a measurement artifact of rebuild-then-immediately-test, so it is removed HERE
 * rather than by loosening the assertions inside scenarios — the value check stays strict,
 * and a genuine "input won't accept text" defect still fails loudly.
 */
async function warmFrontend(): Promise<void> {
  const base = process.env.BASE_URL || "http://localhost:3000"
  for (const path of ["/login", "/dashboard"]) {
    try {
      await fetch(`${base}${path}`, { redirect: "manual" })
    } catch {
      // A warm-up is best-effort: if the frontend is genuinely unreachable, the first
      // scenario will say so far more clearly than a warm-up failure would.
    }
  }
}

/**
 * Clear a learner's onboarding answers so the wizard starts blank. The desktop and mobile
 * projects share one database, so the desktop onboarding run would otherwise pre-fill (and
 * un-gate) the mobile run. Resetting via the API keeps the onboarding test idempotent per project.
 */
export async function resetOnboarding(email: string): Promise<void> {
  const auth = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password: WALK_PASSWORD }),
  })
  if (!auth.ok) throw new Error(`learner auth failed: ${auth.status}`)
  const token = (await auth.json()).access_token
  await fetch(`${API}/users/me`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({
      goal: "", learning_track: "", focus_areas: "", onboarding_completed: false,
    }),
  })
}

/**
 * Click "Finish reading" and wait for the act to actually register.
 *
 * Same lesson as the login helper, in a different place: a visible button is not an
 * interactive one. On the mobile project (CPU-throttled emulation) a single click can land
 * before React has attached the handler, producing no state change and a `toBeHidden()`
 * failure that reads like a UI bug rather than a lost click.
 *
 * Retrying is safe because the act is idempotent server-side — `record_reading_finished`
 * keeps the FIRST timestamp and never overwrites it, so N clicks and one click are the
 * same fact. If the button genuinely never hides, this still fails, just after saying so
 * for a reason that points at the right thing.
 */
export async function finishReading(page: Page): Promise<void> {
  // "(ed)?" — the lesson page's own copy is "I've Finished Reading"; matching both the
  // present and past-tense phrasing keeps this helper working across a copy change instead
  // of silently going stale again (STEP 14, 2026-09-04: found broken against the live build).
  const finish = page.getByRole("button", { name: /finish(ed)? reading/i })
  await expect(finish).toBeVisible()
  await expect(async () => {
    await finish.click()
    await expect(finish).toBeHidden({ timeout: 3_000 })
  }).toPass({ timeout: 45_000 })
}

/**
 * Sign in through the real form. Mirrors admin.ts's hydration-revert-safe fill (a value written
 * before React finishes hydrating can be silently reverted on mount). Waits for the post-login
 * destination: /onboarding for a learner who hasn't onboarded, else /dashboard.
 */
export async function loginAsLearner(page: Page, email: string): Promise<void> {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  const emailInput = page.locator('input[type="email"]')
  const passwordInput = page.locator('input[type="password"]')
  await emailInput.waitFor({ state: "visible" })

  // THE CLICK IS INSIDE THE RETRY, and that is the fix. This helper already re-filled the
  // fields five times, so it survived hydration clearing the inputs — but it then clicked
  // exactly once. A held value is not proof the page is interactive: on the mobile project
  // the inputs kept their text while React had not yet attached the form's submit handler,
  // so that single click produced no request at all (verified — even a programmatic
  // `form.requestSubmit()` did nothing at that moment). The result was an intermittent
  // mobile-only login timeout that looked like a routing bug.
  //
  // Leaving /login is therefore the success condition: submission itself is the readiness
  // signal, and re-submitting valid credentials is idempotent.
  await expect(async () => {
    await emailInput.fill(email)
    await passwordInput.fill(WALK_PASSWORD)
    await expect(emailInput).toHaveValue(email, { timeout: 1_000 })
    await expect(passwordInput).toHaveValue(WALK_PASSWORD, { timeout: 1_000 })
    await page.locator('button[type="submit"]').click()
    await expect(page).not.toHaveURL(/\/login/, { timeout: 5_000 })
  }).toPass({ timeout: 90_000 })

  // `waitUntil: "commit"` — the assertion here is that navigation HAPPENED, not that
  // every asset finished. The default waits for the full `load` event, which the mobile
  // project (CPU-throttled device emulation, Lucy's artwork on the dashboard) regularly
  // exceeds; desktop passed the same code. That produced a login timeout reported against
  // whichever test happened to run first — a failure pointing nowhere near its cause.
  await page.waitForURL(/\/(dashboard|onboarding)/, { timeout: 30_000, waitUntil: "commit" })
}

/**
 * Collect uncaught page errors and console.error output across a page's lifetime. Uncaught
 * exceptions (pageerror) are always real breakage. console.error is noisier, so a small
 * allow-list filters framework/browser noise that is not a learner-visible defect.
 */
export function attachRuntimeGuard(page: Page) {
  const pageErrors: string[] = []
  const consoleErrors: string[] = []
  // Harness noise — NOT app-logic breakage. Genuine app errors ("Cannot read properties of…",
  // React hydration #, "is not a function") do not match these and are still caught.
  //   • access control checks / Load failed / Failed to load resource — WebKit intermittently
  //     rejects the Next.js dev-rewrite PROXY responses (page :3000 → Next proxies → backend).
  //     Same-origin; in production the same relative /api/v1 is proxied by nginx and real iOS
  //     Safari never hits this. The mobile UI still renders (primary calls succeed) — these are
  //     duplicate/retry legs failing, the split-origin dev-proxy equivalent of a favicon 404.
  const IGNORE = [
    /favicon/i,
    /ResizeObserver loop/i,
    /Download the React DevTools/i,
    /\[Fast Refresh\]/i,
    /access control checks/i,
    /Load failed/i,
    /Failed to load resource/i,
    // Dev-server HMR chunk — does not exist in production builds; loading it can flake
    // mid-navigation under rapid route sweeps and cascades one axios abort with it.
    /noop-turbopack-hmr/i,
  ]
  const keep = (text: string) => !IGNORE.some((re) => re.test(text))
  page.on("pageerror", (err) => {
    const msg = String(err?.message ?? err)
    if (keep(msg)) pageErrors.push(msg)
  })
  page.on("console", (msg) => {
    if (msg.type() !== "error") return
    if (keep(msg.text())) consoleErrors.push(msg.text())
  })
  return {
    /** Assert no uncaught exception fired. Hard failure — this is never acceptable. */
    assertNoPageErrors(context: string) {
      expect(pageErrors, `uncaught runtime error(s) during ${context}:\n${pageErrors.join("\n")}`)
        .toHaveLength(0)
    },
    consoleErrors,
    pageErrors,
  }
}
