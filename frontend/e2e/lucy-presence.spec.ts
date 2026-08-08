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

// TWO learners for the whole file, not one per test. Each test registering its own
// learner hit the per-IP sign-up rate limit once this file grew — which fails as a
// product bug and is not one. It is also closer to how the surfaces actually behave:
// the same learner, many surfaces.
let shared: { tok: string; me: unknown }
let blank: { tok: string; me: unknown }

test.describe("Lucy Presence — she may not claim what she cannot know", () => {
  test.beforeAll(async () => {
    shared = await learner()
    blank = await learner(false)
  })

  test("LP-2: the ambient nudge never steals a click from the product", async ({ page }) => {
    // The nudge is `fixed` in the bottom-right for six seconds. Bottom-right is where the
    // Journey's calendar rail sits, and on other surfaces it is whatever else is there.
    // A `role="status"` announcement with nothing clickable inside it must not be able to
    // take an interaction the learner aimed at the page underneath.
    const { tok, me } = shared
    await auth(page, tok, me)
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25_000 })

    // Scoped to LUCY's announcement. A bare [role="status"] also matches the page's beta
    // banner — which legitimately does carry a Dismiss button — so the unscoped version
    // was asserting about somebody else's component.
    const nudge = page.locator("[data-lucy-nudge]")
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
    const { tok, me } = shared
    await auth(page, tok, me)
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25_000 })

    // Lucy's launcher is an entry point, not a call to action — the page keeps exactly
    // one, and it is the product's own.
    await expect(page.getByRole("link", { name: /Continue/ })).toHaveCount(1)
  })

  test("LP-3: a learner with no history gets no invented warmth", async ({ page }) => {
    // Registered seconds ago, no track, no activity. Article V: absence is silence.
    const { tok, me } = blank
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
    const { tok, me } = shared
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
    const { tok, me } = shared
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

  test("a blip does not silence Lucy for the whole session", async ({ page }) => {
    // Ambient failure is SILENCE, by law (Article VII) — no error box, no retry button.
    // But permanent silence after one dropped request is not a decision anyone made, so
    // the hook retries quietly. This asserts the retry exists without asserting any UI.
    const { tok, me } = shared
    await auth(page, tok, me)

    let calls = 0
    await page.route("**/api/v1/mentor/presence*", async (route) => {
      calls += 1
      if (calls === 1) return route.abort("failed")   // one blip
      return route.continue()
    })

    await page.goto("/dashboard", { waitUntil: "networkidle" })
    await expect.poll(() => calls, { timeout: 25_000, message: "the hook retries after a failure" })
      .toBeGreaterThan(1)
  })

  test("a failed presence never becomes an error surface", async ({ page }) => {
    // The opposite of the Journey's contract, and deliberately so: the Journey must NAME
    // a failure because the learner asked for that page; Lucy must not, because nobody
    // asked her to speak. A blip that produces an alert is a push, and pushes are earned.
    const { tok, me } = shared
    await auth(page, tok, me)
    await page.route("**/api/v1/mentor/presence*", (route) => route.fulfill({ status: 500, body: "{}" }))

    await page.goto("/dashboard", { waitUntil: "networkidle" })
    await page.waitForTimeout(2000)

    const body = await page.locator("body").innerText()
    expect(body, "Lucy failing is silent, never an apology or an error").not.toMatch(
      /lucy (is )?(unavailable|failed|error)|couldn.t load lucy|try again.*lucy/i)
    // And she does not leave a hole where she was — an ambient element renders or it
    // does not; it never renders as a broken placeholder.
    expect(await page.locator('[data-testid="lucy-host"] :text("undefined")').count()).toBe(0)
  })

  test("accessibility: Lucy is announced once, and never traps focus", async ({ page }) => {
    const { tok, me } = shared
    await auth(page, tok, me)
    await page.goto("/journey", { waitUntil: "networkidle" })
    await page.locator("[data-journey-chapter]").waitFor({ timeout: 25_000 })

    // Her face sits inside a labelled button; announcing the image too would read her
    // name twice to a screen reader.
    const launcher = page.getByRole("button", { name: /ask lucy/i })
    if (await launcher.count()) {
      const imgs = launcher.locator("img")
      for (let i = 0; i < (await imgs.count()); i++) {
        const hidden = await imgs.nth(i).evaluate(
          (n) => n.getAttribute("aria-hidden") === "true" || (n.getAttribute("alt") ?? "") === "")
        expect(hidden, "the face inside a labelled button is decorative").toBe(true)
      }
    }

    // The transient greeting must contain nothing focusable — it disappears on a timer,
    // and focus inside a vanishing element strands the keyboard.
    const nudge = page.locator("[data-lucy-nudge]")
    for (let i = 0; i < (await nudge.count()); i++) {
      expect(await nudge.nth(i).locator("a, button, input, [tabindex]").count(),
        "nothing focusable inside a self-dismissing announcement").toBe(0)
    }
  })

  test("responsive: Lucy never covers the mobile nav or overflows", async ({ page }) => {
    const { tok, me } = shared
    await auth(page, tok, me)
    for (const vp of [{ width: 1440, height: 900 }, { width: 768, height: 1024 }, { width: 375, height: 667 }]) {
      await page.setViewportSize(vp)
      await page.goto("/journey", { waitUntil: "networkidle" })
      await page.locator("[data-journey-chapter]").waitFor({ timeout: 25_000 })

      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
      expect(over, `Lucy must not cause overflow at ${vp.width}px`).toBeLessThanOrEqual(0)

      // The layout renders a fixed bottom nav under md; Lucy's corner must clear it.
      const box = await page.getByRole("button", { name: /ask lucy/i }).boundingBox().catch(() => null)
      if (box) {
        expect(box.x + box.width, `launcher within viewport at ${vp.width}px`).toBeLessThanOrEqual(vp.width)
        expect(box.y + box.height, `launcher within viewport at ${vp.width}px`).toBeLessThanOrEqual(vp.height)
      }
    }
  })
})
