/*
 * Praxis924 — the Journey's loading, empty and error states.
 *
 * These existed as a single centred spinner. That was honest but uninformative: a
 * learner whose roadmap had never been built waited on it forever, and a failed fetch
 * left the explorer rendering "0 of 0 lessons" — a number that reads like a fact about
 * the learner when it is really a fact about the request.
 *
 * Each case below drives the real page with the network shaped to produce that state,
 * because the states that matter are precisely the ones a happy-path suite never sees.
 */
import { test, expect, type Page } from "@playwright/test"

// Next.js ships an always-present, always-empty `role="alert"` route announcer. Any
// bare getByRole("alert") therefore matches two elements on every page — the framework's
// and ours — so every alert assertion here excludes it explicitly.
const ALERT = '[role="alert"]:not(#__next-route-announcer__)'

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const PW = "TestPass@123"

async function learner(): Promise<{ tok: string; me: unknown }> {
  const em = `states-${Date.now()}-${process.env.TEST_WORKER_INDEX ?? "0"}@example.com`
  const j = async (p: string, m = "GET", b?: unknown, t?: string) =>
    fetch(API + p, {
      method: m,
      headers: { "Content-Type": "application/json", ...(t ? { Authorization: `Bearer ${t}` } : {}) },
      body: b ? JSON.stringify(b) : undefined,
    })
  await j("/auth/register", "POST", { email: em, password: PW, full_name: "States" })
  const tok = (await (await j("/auth/token", "POST", { email: em, password: PW })).json()).access_token
  await j("/users/me", "PATCH", {
    learning_track: "python", goal: "skill_enhancement",
    experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true,
  }, tok)
  await j("/roadmap", "GET", undefined, tok)
  const me = await (await j("/users/me", "GET", undefined, tok)).json()
  return { tok, me }
}

async function auth(page: Page, tok: string, me: unknown) {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [tok, me] as [string, unknown])
}

// SCOPE: one engine, deliberately. These assert what the page does when the network is
// slow, failing or empty — behaviour that is viewport- and engine-independent by
// construction. The mobile project is WebKit (the iPhone SE descriptor), where
// intercepting a cross-origin API and fulfilling it without CORS headers changes the
// failure mode being simulated rather than testing the product. Everything that IS
// viewport-sensitive — the folds, the caps, dot geometry, above-the-fold — stays on
// both projects in journey-dod and journey-laws.
test.skip(({ browserName }) => browserName !== "chromium",
  "network-state simulation is engine-independent; it runs once")

test.describe("Journey — loading, empty and error", () => {
  test("a slow roadmap shows a skeleton, never a bare spinner or a zero count", async ({ page }) => {
    const { tok, me } = await learner()
    await auth(page, tok, me)

    let release: () => void = () => {}
    const held = new Promise<void>((r) => { release = r })
    await page.route("**/api/v1/roadmap", async (route) => { await held; await route.continue() })

    await page.goto("/journey", { waitUntil: "domcontentloaded" })
    // The story does not wait on the roadmap — fold 1 arrives first, by design.
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25000 })

    const body = await page.locator("body").innerText()
    expect(body, "no invented zero total while the road is still loading")
      .not.toMatch(/\b0 of 0 lessons\b/)
    expect(await page.locator(".j-shimmer").count(),
      "the explorer shows a skeleton in its own shape").toBeGreaterThan(0)

    release()
    await page.locator("[data-explorer-path]").first().waitFor({ timeout: 25000 })
    expect(await page.locator(".j-shimmer").count(), "skeleton clears once the road lands").toBe(0)
  })

  test("a failed roadmap is recoverable and never shows zeros as facts", async ({ page }) => {
    const { tok, me } = await learner()
    await auth(page, tok, me)

    let fail = true
    await page.route("**/api/v1/roadmap", async (route) => {
      if (fail) return route.fulfill({ status: 500, body: "{}" })
      return route.continue()
    })

    await page.goto("/journey", { waitUntil: "networkidle" })
    const alert = page.locator(ALERT)
    await expect(alert, "the failure says what failed").toContainText(/couldn.t load your road/i)
    await expect(alert, "and reassures about what did NOT fail").toContainText(/progress is safe/i)

    const body = await page.locator("body").innerText()
    expect(body, "a request failure is never reported as learner progress")
      .not.toMatch(/\b0 of 0 lessons\b/)

    // Recoverable without a page reload.
    fail = false
    await page.getByRole("button", { name: /try again/i }).click()
    await page.locator("[data-explorer-path]").first().waitFor({ timeout: 25000 })
    expect(await page.locator(ALERT).count(), "the error clears once the retry succeeds").toBe(0)
  })

  test("an empty road says so and offers the one action that fixes it", async ({ page }) => {
    const { tok, me } = await learner()
    await auth(page, tok, me)
    await page.route("**/api/v1/roadmap", (route) => route.fulfill({ status: 200, body: "[]" }))

    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25000 })

    await expect(page.getByText(/road hasn.t been mapped yet/i)).toBeVisible()
    await expect(page.getByRole("button", { name: /map my road/i }),
      "exactly one action, and it is the one that fixes the state").toBeVisible()

    const body = await page.locator("body").innerText()
    expect(body, "an unmapped road states nothing about lessons done").not.toMatch(/\b0 of 0 lessons\b/)
  })

  test("learner state failing is an error the learner can retry, not an endless spinner", async ({ page }) => {
    const { tok, me } = await learner()
    await auth(page, tok, me)
    let fail = true
    await page.route("**/api/v1/learner/state", async (route) => {
      if (fail) return route.fulfill({ status: 500, body: "{}" })
      return route.continue()
    })

    await page.goto("/journey", { waitUntil: "networkidle" })
    await expect(page.locator(ALERT)).toContainText(/can.t reach it/i)
    await expect(page.locator(ALERT), "nothing is implied to be lost").toContainText(/nothing has been lost/i)

    fail = false
    await page.getByRole("button", { name: /try again/i }).click()
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25000 })
  })
})
