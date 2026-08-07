/*
 * Praxis924 — The Journey acceptance (ADR 0031, v5-approved design).
 *
 * Pins the philosophy, not the pixels:
 * - the page carries exactly ONE call to action ("Continue →"), and it reaches the
 *   learner's actual next lesson inside the 30-second ceiling;
 * - the word "Week" never appears — the learner reads paths, not scheduling units;
 * - the dashboard's mission line still opens this page (entry point, not duplicate);
 * - the journey never claims completion ("The journey continues…" is present).
 */
import { test, expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const TEST_PASSWORD = "TestPass@123"
const TEST_EMAIL = `journey-${Date.now()}@example.com`

let accessToken = ""
let refreshToken = ""

async function apiSetup(): Promise<void> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD, full_name: "Journey Test" }),
  })
  if (!reg.ok) throw new Error(`Register failed: ${reg.status} - ${await reg.text()}`)
  const login = await fetch(`${API}/auth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD }),
  })
  if (!login.ok) throw new Error(`Login failed: ${login.status}`)
  const data = await login.json()
  accessToken = data.access_token
  refreshToken = data.refresh_token
  const patch = await fetch(`${API}/users/me`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify({
      learning_track: "python", goal: "skill_enhancement",
      experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true,
    }),
  })
  if (!patch.ok) throw new Error(`profile patch failed: ${patch.status}`)
  // Materialize the roadmap so unlocks/journey have their sequence.
  await fetch(`${API}/roadmap`, { headers: { Authorization: `Bearer ${accessToken}` } })
}

async function injectAuth(page: Page): Promise<void> {
  const meRes = await fetch(`${API}/users/me`, { headers: { Authorization: `Bearer ${accessToken}` } })
  if (!meRes.ok) throw new Error(`GET /users/me failed: ${meRes.status}`)
  const profile = await meRes.json()
  await page.goto("/login", { waitUntil: "domcontentloaded" })
  await page.evaluate(
    ({ token, refresh, user }) => {
      localStorage.setItem("token", token)
      localStorage.setItem("refreshToken", refresh)
      localStorage.setItem("user", JSON.stringify(user))
    },
    { token: accessToken, refresh: refreshToken, user: profile },
  )
}

test.describe("The Journey — philosophy acceptance", () => {
  test.beforeAll(async () => {
    await apiSetup()
  })

  test("one CTA, and it starts the learner's actual next lesson within 30s", async ({ page }) => {
    await injectAuth(page)
    const started = Date.now()
    await expect(async () => {
      await page.goto("/roadmap", { waitUntil: "domcontentloaded", timeout: 45_000 })
    }).toPass({ timeout: 60_000 })

    const cta = page.getByRole("link", { name: /Continue/ })
    await expect(cta).toBeVisible({ timeout: 20_000 })
    await expect(cta, "exactly one call to action on the whole page").toHaveCount(1)

    // The engine's truth about what Continue must open.
    const m = await (await fetch(`${API}/mentor/mission`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    })).json()
    const first = (m.items ?? []).find((i: { state: string }) => i.state === "pending") ?? m.items?.[0]

    // The mobile tab bar is fixed; scroll the CTA clear before clicking so the
    // test measures the product, not an obscured hit target.
    await cta.scrollIntoViewIfNeeded()
    await cta.click()
    if (first?.lesson_id) {
      await expect(page).toHaveURL(new RegExp(`/learn/lessons/${first.lesson_id}`), { timeout: 20_000 })
    } else {
      await expect(page).toHaveURL(/\/learn/, { timeout: 20_000 })
    }
    expect(Date.now() - started, "read → first surface inside 30s").toBeLessThan(30_000)
  })

  test("the learner never reads scheduling units or completion", async ({ page }) => {
    await injectAuth(page)
    await expect(async () => {
      await page.goto("/roadmap", { waitUntil: "networkidle", timeout: 45_000 })
    }).toPass({ timeout: 60_000 })

    await expect(page.getByText(/Week \d/)).toHaveCount(0)                 // never weeks
    await expect(page.getByText("The journey continues…")).toBeVisible()   // never complete
  })

  test("the dashboard's mission line remains the entry point", async ({ page }) => {
    await injectAuth(page)
    await expect(async () => {
      await page.goto("/dashboard", { waitUntil: "domcontentloaded", timeout: 45_000 })
    }).toPass({ timeout: 60_000 })

    const line = page.getByTestId("mission-line")
    await expect(line).toBeVisible({ timeout: 20_000 })
    await line.click()
    await expect(page).toHaveURL(/\/roadmap/, { timeout: 20_000 })
  })
})
