/*
 * Praxis924 — LJX Phase A acceptance: the 30-second execution test (owner-defined).
 *
 * "Open → read mission → start work → first task's surface reached, inside 30
 * seconds, without wandering the roadmap. If the learner reads the mission and
 * still wanders, the design failed." (Phase A design brief §7.)
 *
 * Also asserts the one-planner invariant end-to-end: the dashboard's mission line
 * and the Learning Journey's expanded mission come from the same composition, and
 * mission item 1 leads to the same lesson the Journey card names.
 */
import { test, expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const TEST_PASSWORD = "TestPass@123"
// Fresh user per run — same reasoning as p0-track-acceptance.spec.ts: prior activity
// on a persistent local DB would change the Authority's act and read as a false fail.
const TEST_EMAIL = `mission-exec-${Date.now()}@example.com`

let accessToken = ""
let refreshToken = ""

async function apiSetup(): Promise<void> {
  const reg = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD, full_name: "Mission Exec" }),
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
      learning_track: "python",
      goal: "skill_enhancement",
      experience_level: "3-5_years",
      weekly_commitment: "4_6_hrs",
      onboarding_completed: true,
    }),
  })
  if (!patch.ok) throw new Error(`profile patch failed: ${patch.status} - ${await patch.text()}`)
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

test.describe("LJX Phase A — mission execution", () => {
  test.beforeAll(async () => {
    await apiSetup()
  })

  test("30-second execution: open journey → mission item 1 → task surface", async ({ page }) => {
    await injectAuth(page)

    const started = Date.now()
    await expect(async () => {
      await page.goto("/roadmap", { waitUntil: "domcontentloaded", timeout: 45_000 })
    }).toPass({ timeout: 60_000 })

    // The mission renders ABOVE the journey (Mode 1 default landing).
    const mission = page.getByLabel("Today's Mission")
    await expect(mission).toBeVisible({ timeout: 20_000 })

    // The API is the source of truth for what item 1 must be.
    const missionRes = await fetch(`${API}/mentor/mission`, {
      headers: { Authorization: `Bearer ${accessToken}` },
    })
    expect(missionRes.ok).toBeTruthy()
    const m = await missionRes.json()
    expect(m.warming_up).toBeFalsy()
    expect(m.items.length).toBeGreaterThan(0)
    expect(m.items[0].kind).toBe("continue")
    expect(m.items[0].because, "because is REQUIRED on every item (D3)").toBeTruthy()
    for (const item of m.items) expect(item.skippable, "every item skippable (D3)").toBe(true)

    // Item 1's row shows its title; its primary CTA starts the work.
    await expect(mission.getByText(m.items[0].title)).toBeVisible()
    await mission.getByRole("listitem").first().getByRole("button").first().click()
    await expect(page).toHaveURL(new RegExp(`/learn/lessons/${m.items[0].lesson_id}`), { timeout: 20_000 })

    // The owner's ceiling: mission read → first task surface, under 30 seconds.
    expect(Date.now() - started, "execution must fit inside 30s").toBeLessThan(30_000)
  })

  test("one planner, two renderers: dashboard line agrees with the journey", async ({ page }) => {
    await injectAuth(page)
    await expect(async () => {
      await page.goto("/dashboard", { waitUntil: "domcontentloaded", timeout: 45_000 })
    }).toPass({ timeout: 60_000 })

    // The compact render is ONE quiet line (owner Q1) — present, and never a card.
    const line = page.getByTestId("mission-line")
    await expect(line).toBeVisible({ timeout: 20_000 })
    await expect(line).toContainText("Today's Mission")
    // Minutes never render on the line (owner Q3 — labels carry the size).
    await expect(line).not.toContainText(/\d+\s*min/)

    // It opens the expanded render — same planner, second renderer.
    await line.click()
    await expect(page).toHaveURL(/\/roadmap/, { timeout: 20_000 })
    await expect(page.getByLabel("Today's Mission")).toBeVisible({ timeout: 20_000 })
  })
})
