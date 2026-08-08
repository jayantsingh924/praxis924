/*
 * Praxis924 — Journey v3 PRODUCTION acceptance (ADR 0031 Am.4 closure evidence).
 *
 * Runs against the LIVE site, and is read-mostly by design: the only write is one
 * clearly-labeled walkthrough learner, the same pattern prod-acceptance.spec.ts already
 * uses. Skipped unless PLAYWRIGHT_BASE_URL is an https origin, so a local run can never
 * touch production by accident.
 *
 *   PLAYWRIGHT_BASE_URL=https://praxis924.com PLAYWRIGHT_API_URL=https://praxis924.com/api/v1 \
 *     npx playwright test e2e/journey-prod-acceptance.spec.ts --project=desktop
 *
 * The point of running these HERE rather than trusting the local suite: a bundle can be
 * green locally and not be the bundle production serves, and the backend image is built
 * by CI rather than by me. Both of those have caught real problems in this project.
 */
import { test, expect } from "@playwright/test"

const BASE = process.env.PLAYWRIGHT_BASE_URL ?? ""
const PROD = BASE.startsWith("https://")
test.skip(!PROD, "journey prod acceptance runs only against an https origin")
test.describe.configure({ mode: "serial" })
test.setTimeout(180_000)

const API = process.env.PLAYWRIGHT_API_URL ?? `${BASE}/api/v1`
// `.test` is a reserved TLD and the API's validator rejects it. Still clearly labelled
// so the row is identifiable in production: this is the one write this suite makes.
const EMAIL = `journey-acceptance-${Date.now()}@praxis924-acceptance.com`
const PASSWORD = "Jv3#Accept2026!prod"
const ALERT = '[role="alert"]:not(#__next-route-announcer__)'

let token = ""
let profile: unknown = null

async function api(path: string, method = "GET", body?: unknown) {
  return fetch(API + path, {
    method,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
}

test.beforeAll(async () => {
  const reg = await api("/auth/register", "POST", { email: EMAIL, password: PASSWORD, full_name: "Journey Acceptance" })
  if (!reg.ok && reg.status !== 409) throw new Error(`register: ${reg.status} ${await reg.text()}`)
  const login = await api("/auth/token", "POST", { email: EMAIL, password: PASSWORD })
  if (!login.ok) throw new Error(`login: ${login.status}`)
  token = (await login.json()).access_token
  await api("/users/me", "PATCH", {
    learning_track: "python", goal: "skill_enhancement",
    experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true,
  })
  await api("/roadmap")
  profile = await (await api("/users/me")).json()
})

test("the backend image carries `pace`, and the estimate stays honest without one", async () => {
  const res = await api("/learner/schedule")
  expect(res.ok, "the projection endpoint answers").toBe(true)
  const s = await res.json()

  // The field shipping is the thing CI builds and I cannot build locally.
  expect(s, "the deployed backend exposes observed pace").toHaveProperty("pace")
  expect(s.pace).toHaveProperty("lessons_per_active_week")
  expect(s.pace).toHaveProperty("typical_lesson_minutes")

  // And it behaves: a learner registered minutes ago has no observable pace, so the
  // correct output is silence. A number here would be the fabrication JS-9 forbids.
  expect(s.confidence, "a brand-new learner is warming up, not confident").toBe("warming_up")
})

test("Journey v3 is the bundle production actually serves", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])

  await page.goto("/journey", { waitUntil: "networkidle" })
  await expect(page.locator("[data-journey-chapter]"), "fold 1 — the story").toBeVisible({ timeout: 30_000 })
  await expect(page.locator("[data-explorer-path]").first(), "fold 2 — the explorer").toBeVisible({ timeout: 30_000 })
  await expect(page.getByRole("link", { name: /Continue/ }), "exactly one CTA").toHaveCount(1)

  // The old URL still works for every existing link and bookmark.
  await page.goto("/roadmap", { waitUntil: "networkidle" })
  await expect(page).toHaveURL(/\/journey/)
})

test("a failed roadmap never becomes learner progress", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])

  let fail = true
  await page.route("**/api/v1/roadmap", (route) => (fail ? route.fulfill({ status: 500, body: "{}" }) : route.continue()))
  await page.goto("/journey", { waitUntil: "networkidle" })

  await expect(page.locator(ALERT), "the failure names itself").toContainText(/couldn.t load your road/i)
  const body = await page.locator("body").innerText()
  expect(body, "a broken request is never rendered as the learner's progress").not.toMatch(/\b0 of 0 lessons\b/)

  // Recoverable in place, without a reload.
  fail = false
  await page.getByRole("button", { name: /try again/i }).click()
  await expect(page.locator("[data-explorer-path]").first()).toBeVisible({ timeout: 30_000 })
  expect(await page.locator(ALERT).count(), "the error clears on success").toBe(0)
})

test("an empty road says so; a slow one skeletons", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])

  await page.route("**/api/v1/roadmap", (route) => route.fulfill({ status: 200, body: "[]" }))
  await page.goto("/journey", { waitUntil: "networkidle" })
  await expect(page.getByText(/road hasn.t been mapped yet/i)).toBeVisible({ timeout: 30_000 })
  await expect(page.getByRole("button", { name: /map my road/i })).toBeVisible()
  await page.unroute("**/api/v1/roadmap")

  let release: () => void = () => {}
  const held = new Promise<void>((r) => { release = r })
  await page.route("**/api/v1/roadmap", async (route) => { await held; await route.continue() })
  await page.goto("/journey", { waitUntil: "domcontentloaded" })
  await expect(page.locator("[data-journey-chapter]"), "the story does not wait on the road").toBeVisible({ timeout: 30_000 })
  expect(await page.locator(".j-shimmer").count(), "the explorer skeletons").toBeGreaterThan(0)
  release()
})

test("deep links, calendar navigation and keyboard all work on production", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])

  await page.goto("/journey", { waitUntil: "networkidle" })
  await page.locator("[data-explorer-path]").first().waitFor({ timeout: 30_000 })

  // Deep link — a shareable link into one chapter must arrive OPEN, not collapsed.
  const slug = await page.locator("[data-explorer-path]").last().getAttribute("data-explorer-path")
  await page.goto(`/journey#path-${slug}`, { waitUntil: "networkidle" })
  const target = page.locator(`[data-explorer-path="${slug}"]`)
  await expect(target.locator("button").first()).toHaveAttribute("aria-expanded", "true", { timeout: 30_000 })

  // Keyboard drives the disclosure.
  const btn = page.locator("[data-explorer-path] button").first()
  await btn.focus()
  const before = await btn.getAttribute("aria-expanded")
  await page.keyboard.press("Enter")
  await page.waitForTimeout(500)
  expect(await btn.getAttribute("aria-expanded"), "Enter toggles the path").not.toBe(before)

  // Accessibility structure survived the deploy.
  expect(await page.locator("h1").count(), "one h1").toBe(1)
  expect(await page.locator("[data-explorer-path] h3").count(),
    "every path is a heading").toBe(await page.locator("[data-explorer-path]").count())
  await expect(btn).toHaveAttribute("aria-controls", /^panel-/)

  // The calendar is navigation: opening it must not add a second call to action.
  await page.locator("[data-journey-rail]").scrollIntoViewIfNeeded()
  await page.locator("[data-journey-rail]").getByRole("button").first().click().catch(() => {})
  await page.waitForTimeout(800)
  await expect(page.getByRole("link", { name: /Continue/ }), "still exactly one CTA").toHaveCount(1)
})

test("the story stays a story on production — the laws hold", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])
  await page.goto("/journey", { waitUntil: "networkidle" })
  await page.locator("[data-journey-chapter]").waitFor({ timeout: 30_000 })

  expect(await page.locator('[data-journey-stop="past"]').count(), "past cap").toBeLessThanOrEqual(2)
  expect(await page.locator('[data-journey-stop="future"]').count(), "future cap").toBeLessThanOrEqual(3)

  const story = [
    await page.locator("[data-journey-chapter]").innerText(),
    ...(await page.locator('[data-journey-stop="past"]').allInnerTexts()),
    ...(await page.locator('[data-journey-stop="future"]').allInnerTexts()),
  ].join("\n")
  expect(story, "no Library counts in the narrative").not.toMatch(/\b\d+\s+(of|\/)\s*\d+\b/)

  // Geometry — the collision that shipped once.
  const off = await page.evaluate(() => {
    const wrap = document.querySelector("[data-journey-chapter]")!.parentElement!
    const spine = Array.from(wrap.children).find((c) => c.tagName === "SPAN" && (c as HTMLElement).offsetHeight > 100)!
    const cx = (e: Element) => { const r = e.getBoundingClientRect(); return (r.left + r.right) / 2 }
    const dots = Array.from(wrap.querySelectorAll("span")).filter((s) => {
      const r = s.getBoundingClientRect()
      return !s.textContent?.trim().replace("✓", "") && r.width > 3 && r.width < 40 && r.height > 3 && r.height < 40
    })
    return Math.max(0, ...dots.map((d) => Math.abs(cx(d) - cx(spine))))
  })
  expect(off, "every dot sits on the spine in production").toBeLessThanOrEqual(1.5)
})
