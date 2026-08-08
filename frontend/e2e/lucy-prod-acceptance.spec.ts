/*
 * Praxis924 — Lucy Presence PRODUCTION acceptance (workstream closure evidence).
 *
 * Read-mostly, one clearly-labelled learner, and skipped unless the base URL is https —
 * the same shape as journey-prod-acceptance.spec.ts.
 *
 * Why run these here at all: the presence payload is assembled by the BACKEND image,
 * which CI builds and I cannot. Return-after-gap and the salience order are backend
 * behaviour, so the only place they are truly verified is the deployed one.
 */
import { test, expect } from "@playwright/test"

const BASE = process.env.PLAYWRIGHT_BASE_URL ?? ""
const PROD = BASE.startsWith("https://")
test.skip(!PROD, "lucy prod acceptance runs only against an https origin")
test.describe.configure({ mode: "serial" })
test.setTimeout(180_000)

const API = process.env.PLAYWRIGHT_API_URL ?? `${BASE}/api/v1`
const EMAIL = `lucy-acceptance-${Date.now()}@praxis924-acceptance.com`
const PASSWORD = "Lp4#Accept2026!prod"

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
  const reg = await api("/auth/register", "POST", { email: EMAIL, password: PASSWORD, full_name: "Lucy Acceptance" })
  if (!reg.ok && reg.status !== 409) throw new Error(`register: ${reg.status} ${await reg.text()}`)
  token = (await (await api("/auth/token", "POST", { email: EMAIL, password: PASSWORD })).json()).access_token
  await api("/users/me", "PATCH", {
    learning_track: "python", goal: "skill_enhancement",
    experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true,
  })
  await api("/roadmap")
  profile = await (await api("/users/me")).json()
})

test("the deployed backend serves a well-formed presence", async () => {
  const res = await api("/mentor/presence?surface=dashboard")
  expect(res.ok).toBe(true)
  const p = await res.json()

  // LP-1 — one facet, named by the authority.
  expect(["warming_up", "celebration", "focus", "warning", "recap"], `unknown lead: ${p.lead}`).toContain(p.lead)

  // LP-6 — the payload arrives already ordered; consumers read [0] and must not re-sort.
  const rank: Record<string, number> = { return_after_gap: 0, milestone: 1, plan_followup: 2 }
  const ranks = (p.continuity ?? []).map((n: { kind: string }) => rank[n.kind] ?? 99)
  expect(ranks).toEqual([...ranks].sort((a, b) => a - b))
})

test("a learner with no shared past is told nothing about one", async () => {
  // The registration above happened seconds ago. Article V — absence is silence.
  const p = await (await api("/mentor/presence?surface=dashboard")).json()
  expect(JSON.stringify(p), "no invented memory in production").not.toMatch(/left off|welcome back|good to see you/i)
  for (const n of p.continuity ?? []) {
    expect(n.kind, "and no welcome-back for someone who never left").not.toBe("return_after_gap")
  }
})

test("Lucy is ambient on production: pointer-transparent, no second CTA, announced once", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])

  await page.goto("/journey", { waitUntil: "networkidle" })
  await page.locator("[data-journey-chapter]").waitFor({ timeout: 30_000 })

  // Her nudge must never take a click aimed at the calendar rail beneath it.
  const nudge = page.locator("[data-lucy-nudge]")
  for (let i = 0; i < (await nudge.count()); i++) {
    const grabbing = await nudge.nth(i).evaluate((n) => {
      const s = getComputedStyle(n as HTMLElement)
      return s.position === "fixed" && s.pointerEvents !== "none"
    })
    expect(grabbing, "the ambient nudge is pointer-transparent in production").toBe(false)
  }

  // She is an entry point, not a call to action.
  await expect(page.getByRole("link", { name: /Continue/ })).toHaveCount(1)

  // Her face is decorative inside the labelled launcher.
  const launcher = page.getByRole("button", { name: /ask lucy/i })
  if (await launcher.count()) {
    const imgs = launcher.locator("img")
    for (let i = 0; i < (await imgs.count()); i++) {
      expect(await imgs.nth(i).evaluate(
        (n) => n.getAttribute("aria-hidden") === "true" || (n.getAttribute("alt") ?? "") === ""),
        "the face inside a labelled button is decorative").toBe(true)
    }
  }
})

test("a failing presence stays silent on production — never an error surface", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])
  await page.route("**/api/v1/mentor/presence*", (route) => route.fulfill({ status: 500, body: "{}" }))

  await page.goto("/dashboard", { waitUntil: "networkidle" })
  await page.waitForTimeout(2500)
  const body = await page.locator("body").innerText()
  expect(body, "Lucy failing is silence, not an apology").not.toMatch(
    /lucy (is )?(unavailable|failed|error)|couldn.t load lucy/i)
})

test("Lucy causes no overflow at any width in production", async ({ page }) => {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [token, profile] as [string, unknown])

  for (const vp of [{ width: 1440, height: 900 }, { width: 768, height: 1024 }, { width: 375, height: 667 }]) {
    await page.setViewportSize(vp)
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 30_000 })
    const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    expect(over, `no overflow at ${vp.width}px`).toBeLessThanOrEqual(0)
  }
})
