/*
 * Praxis924 — Lucy Presence correctness (LP-1..LP-6).
 *
 * The P0 contract for this workstream is not layout: it is that **Lucy never makes an
 * unsupported claim about the learner**. The Journey shipped three defects of exactly
 * that shape — a positional tick, a false "crossed", a failed request rendered as
 * progress — and Lucy's payload is language *about the learner*, so the same class of
 * bug is both easier to write and harder to see.
 *
 * These drive the ambient surfaces (LP-R1: Lucy stays in the corner; the Dashboard is
 * not reopened) and assert the rules that keep her honest.
 */
import { test, expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const PW = "TestPass@123"

async function learner(withTrack = true): Promise<{ tok: string; me: unknown }> {
  const em = `lucy-${Date.now()}-${process.env.TEST_WORKER_INDEX ?? "0"}@example.com`
  const j = async (p: string, m = "GET", b?: unknown, t?: string) =>
    fetch(API + p, {
      method: m,
      headers: { "Content-Type": "application/json", ...(t ? { Authorization: `Bearer ${t}` } : {}) },
      body: b ? JSON.stringify(b) : undefined,
    })
  await j("/auth/register", "POST", { email: em, password: PW, full_name: "Lucy Test" })
  const tok = (await (await j("/auth/token", "POST", { email: em, password: PW })).json()).access_token
  if (withTrack) {
    await j("/users/me", "PATCH", {
      learning_track: "python", goal: "skill_enhancement",
      experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true,
    }, tok)
    await j("/roadmap", "GET", undefined, tok)
  }
  const me = await (await j("/users/me", "GET", undefined, tok)).json()
  return { tok, me }
}

async function auth(page: Page, tok: string, me: unknown) {
  await page.addInitScript(([t, u]) => {
    localStorage.setItem("token", t as string)
    localStorage.setItem("user", JSON.stringify(u))
  }, [tok, me] as [string, unknown])
}

test.describe("Lucy Presence — she may not claim what she cannot know", () => {
  test("LP-2: the ambient nudge never steals a click from the product", async ({ page }) => {
    // The nudge is `fixed` in the bottom-right for six seconds. Bottom-right is where the
    // Journey's calendar rail sits, and on other surfaces it is whatever else is there.
    // A `role="status"` announcement with nothing clickable inside it must not be able to
    // take an interaction the learner aimed at the page underneath.
    const { tok, me } = await learner()
    await auth(page, tok, me)
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25_000 })

    const nudge = page.locator('[role="status"]').filter({ hasText: /./ })
    const count = await nudge.count()
    for (let i = 0; i < count; i++) {
      const el = nudge.nth(i)
      const fixedAndPointerGrabbing = await el.evaluate((n) => {
        const s = getComputedStyle(n as HTMLElement)
        return s.position === "fixed" && s.pointerEvents !== "none"
      })
      expect(fixedAndPointerGrabbing,
        "a fixed ambient announcement must be pointer-transparent").toBe(false)
    }
  })

  test("LP-2: Lucy adds no second call to action to a surface", async ({ page }) => {
    const { tok, me } = await learner()
    await auth(page, tok, me)
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25_000 })

    // Lucy's launcher is an entry point, not a call to action — the page keeps exactly
    // one, and it is the product's own.
    await expect(page.getByRole("link", { name: /Continue/ })).toHaveCount(1)
  })

  test("LP-3: a learner with no history gets no invented warmth", async ({ page }) => {
    // Registered seconds ago, no track, no activity. Article V: absence is silence.
    const { tok, me } = await learner(false)
    await auth(page, tok, me)

    const res = await fetch(`${API}/mentor/presence?surface=dashboard`, {
      headers: { Authorization: `Bearer ${tok}` },
    })
    expect(res.ok).toBe(true)
    const p = await res.json()

    expect(p.continuity ?? [], "no history means no continuity threads").toHaveLength(0)
    for (const note of p.continuity ?? []) {
      expect(note.kind, "and certainly no welcome-back").not.toBe("return_after_gap")
    }
    // She may be warming up, or she may point at the mission spine. What she may NOT do
    // is narrate a relationship that has not happened yet.
    expect(JSON.stringify(p), "nothing claims a shared past").not.toMatch(/left off|welcome back|good to see you/i)
  })

  test("LP-1: one facet, not an assembled digest", async ({ page }) => {
    const { tok, me } = await learner()
    await auth(page, tok, me)
    const res = await fetch(`${API}/mentor/presence?surface=dashboard`, {
      headers: { Authorization: `Bearer ${tok}` },
    })
    const p = await res.json()

    // `lead` is singular by contract. A surface renders THAT one; it may not compose two
    // because both happen to be available.
    expect(typeof p.lead, "the authority names one facet").toBe("string")
    expect(["warming_up", "celebration", "focus", "warning", "recap"],
      `unknown lead: ${p.lead}`).toContain(p.lead)
  })

  test("LP-6: continuity is ordered by the authority, not by each surface", async ({ page }) => {
    // Consumers read notes[0]. If ordering lived in the surfaces, three of them would
    // agree today and drift apart later — the rival-deriver defect in its quietest form.
    const { tok, me } = await learner()
    await auth(page, tok, me)
    const res = await fetch(`${API}/mentor/presence?surface=dashboard`, {
      headers: { Authorization: `Bearer ${tok}` },
    })
    const p = await res.json()
    const rank: Record<string, number> = { return_after_gap: 0, milestone: 1, plan_followup: 2 }
    const ranks = (p.continuity ?? []).map((n: { kind: string }) => rank[n.kind] ?? 99)
    expect(ranks, "the payload arrives already ordered by salience")
      .toEqual([...ranks].sort((a, b) => a - b))
  })
})
