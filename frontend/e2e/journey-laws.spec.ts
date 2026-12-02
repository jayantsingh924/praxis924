/*
 * Praxis924 — the Journey's editorial laws (ADR 0031 Amendment 2).
 *
 * WHY THIS FILE EXISTS. ADR 0031 already said, in these words, that "a learner should
 * never leave the Journey page feeling that they viewed a curriculum". v1 shipped the
 * whole track above the hero anyway — every path, each with its lesson count, the
 * chapter pushed below the fold. The philosophy was written and still lost, so
 * restating it a second time would protect nothing. An ADR can be forgotten by a
 * person; a test cannot.
 *
 * These assert LAWS, never pixels — nothing here breaks when spacing, colour or
 * typography change, and everything here breaks the moment the page starts becoming a
 * curriculum browser again:
 *
 *   CL-1  past stops are COMPLETED, never merely earlier in the syllabus
 *   CL-2  the chapter is visible without scrolling (1440 and 375)
 *   CL-3  no "N of M" counts anywhere — that is Library language
 *   CL-4  past <= 2, future <= 3; the rest is collapsed, not shrunk
 *   CL-6  a current chapter always exists
 *   CL-7  every dot sits ON the spine, and no dot overlaps any text
 *
 * CL-7 was added after a collision shipped: the dots were positioned with
 * `left: var(--rail)` inside each stop's own `relative` box, which begins AFTER the
 * wrapper's padding, while the spine was positioned against the wrapper. Every dot
 * landed 56px to the right — on top of the heading. The laws above all passed, because
 * they assert SEMANTICS and this was GEOMETRY. When geometry can collide, geometry is
 * correctness, not preference.
 */
import { test, expect, type Page } from "@playwright/test"

const API = process.env.PLAYWRIGHT_API_URL ?? "http://localhost:8000/api/v1"
const TEST_PASSWORD = "TestPass@123"
const TEST_EMAIL = `journey-laws-${Date.now()}@example.com`

const PAST_CAP = 2
const FUTURE_CAP = 3

let accessToken = ""
let refreshToken = ""

async function api(path: string, init: RequestInit = {}) {
  return fetch(`${API}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      ...(init.headers ?? {}),
    },
  })
}

async function apiSetup(): Promise<void> {
  const reg = await api("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD, full_name: "Journey Laws" }),
  })
  if (!reg.ok) throw new Error(`Register failed: ${reg.status} - ${await reg.text()}`)
  const login = await api("/auth/token", {
    method: "POST",
    body: JSON.stringify({ email: TEST_EMAIL, password: TEST_PASSWORD }),
  })
  if (!login.ok) throw new Error(`Login failed: ${login.status}`)
  const data = await login.json()
  accessToken = data.access_token
  refreshToken = data.refresh_token
  const patch = await api("/users/me", {
    method: "PATCH",
    body: JSON.stringify({
      learning_track: "python", goal: "skill_enhancement",
      experience_level: "3-5_years", weekly_commitment: "4_6_hrs", onboarding_completed: true,
    }),
  })
  if (!patch.ok) throw new Error(`profile patch failed: ${patch.status}`)
  await api("/roadmap")
  skippedPath = (await walkIntoTheTrack()).skipped
}

/** A path the learner deliberately never opened, sitting BEFORE their current one. */
let skippedPath = ""

/**
 * Reproduce the SHAPE the regression lived in — without this the suite is theatre.
 *
 * A freshly-registered learner sits on the first stop, so `past` is empty and v1's
 * uncapped, positional past renders nothing: every law below would pass against the
 * very code that shipped the bug. The owner's screenshot showed the opposite state —
 * a learner partway in, with the whole earlier curriculum stacked above the hero.
 *
 * So the fixture finishes the first path outright and opens a lesson in a later one.
 * That gives us both halves of CL-1 at once: genuinely completed stops that MAY be
 * shown as past, and untouched stops that sort earlier and MUST NOT be.
 */
async function walkIntoTheTrack(): Promise<{ skipped: string }> {
  const state = await (await api("/learner/state")).json()
  const stops: { path: string; name: string }[] = state.journey ?? []
  if (stops.length < 3) throw new Error(`fixture needs >= 3 paths, track has ${stops.length}`)

  // /roadmap is the only surface that hands out lesson ids per path.
  type Week = { path_slug: string; tasks: { lesson_id?: string }[] }
  const weeks: Week[] = await (await api("/roadmap")).json()
  const lessonsOf = (slug: string) =>
    weeks.filter((w) => w.path_slug === slug).flatMap((w) => w.tasks)
         .map((t) => t.lesson_id).filter(Boolean) as string[]

  // Finish stop #1 outright — one stop that is legitimately settled history.
  for (const id of lessonsOf(stops[0].path)) {
    await api(`/progress/lessons/${id}/complete`, { method: "POST", body: "{}" })
  }

  // Then step into stop #3, leaving stop #2 UNTOUCHED. That skip is the whole point:
  // anything classifying by POSITION now shows stop #2 as the learner's own past.
  // Step in DEEP, not just one stop along: the caps only get exercised when several
  // stops sort behind the chapter. At stop #2 v1's past held one item and slipped
  // under the cap of 2, so CL-4 passed against the code that shipped the bug.
  // Deepest stop available: with only four seeded paths this is the only way to get
  // several stops sorting behind the chapter. The CAPS are proved in
  // journey-editorial.spec.ts instead — a four-path track cannot overflow them, so
  // asserting them here would look like coverage without being any.
  const deep = stops.length - 1
  const target = lessonsOf(stops[deep].path)[0]
  if (!target) throw new Error(`fixture: no lesson found in "${stops[deep].name}"`)
  // POST /open, not GET — the GET only READS progress, so the first version of this
  // fixture recorded no activity at all: the learner stayed on stop #2 and the suite
  // passed against v1's positional code. A fixture that cannot reproduce the bug is
  // worse than no test, because it reports safety.
  const opened = await api(`/progress/lessons/${target}/open`, { method: "POST", body: "{}" })
  if (!opened.ok) throw new Error(`fixture: could not open lesson: ${opened.status}`)

  // Prove the shape actually landed, rather than assuming it did.
  const after = await (await api("/learner/state")).json()
  const chapter = after.resume?.current_lesson?.path?.name
  if (chapter !== stops[deep].name) {
    throw new Error(`fixture: expected the chapter to be "${stops[deep].name}", got "${chapter}"`)
  }
  if (deep < 2) throw new Error(`fixture: only ${deep} stops behind the chapter`)
  return { skipped: stops[1].name }
}

async function openJourney(page: Page): Promise<void> {
  const meRes = await api("/users/me")
  if (!meRes.ok) throw new Error(`GET /users/me failed: ${meRes.status}`)
  const profile = await meRes.json()
  // Seed auth BEFORE any document runs, not by visiting /login and evaluating after.
  // The login page redirects once it sees a session, and that navigation raced the
  // evaluate ("Execution context was destroyed") — a harness flake that looks exactly
  // like a product failure in CI.
  await page.addInitScript(
    ({ token, refresh, user }) => {
      localStorage.setItem("token", token)
      localStorage.setItem("refreshToken", refresh)
      localStorage.setItem("user", JSON.stringify(user))
    },
    { token: accessToken, refresh: refreshToken, user: profile },
  )
  await expect(async () => {
    await page.goto("/journey", { waitUntil: "domcontentloaded", timeout: 45_000 })
  }).toPass({ timeout: 60_000 })
  await expect(page.locator("[data-journey-chapter]")).toBeVisible({ timeout: 20_000 })
}

test.describe("Journey — editorial laws (ADR 0031 Am.2)", () => {
  test.beforeAll(async () => {
    await apiSetup()
  })

  test("CL-4/CL-6: the neighbourhood is capped, and a chapter always exists", async ({ page }) => {
    await openJourney(page)

    // CL-6 — exactly one chapter. Zero is an invalid journey, not an empty one.
    await expect(page.locator("[data-journey-chapter]"),
      "a Journey without a current chapter is an invalid state").toHaveCount(1)

    // CL-4 — the caps. This is the assertion v1 would have failed: it rendered the
    // whole track, so `past` was the size of the curriculum.
    const past = await page.locator('[data-journey-stop="past"]').count()
    const future = await page.locator('[data-journey-stop="future"]').count()
    expect(past, `past stops must be <= ${PAST_CAP} (Journey is editorial, not exhaustive)`)
      .toBeLessThanOrEqual(PAST_CAP)
    expect(future, `future stops must be <= ${FUTURE_CAP}`).toBeLessThanOrEqual(FUTURE_CAP)
  })

  test("CL-1: every stop shown as past was actually completed", async ({ page }) => {
    await openJourney(page)

    // The engine's truth, not the page's claim: a name in the past region must be a
    // path the learner genuinely finished. v1 put unstarted paths here purely because
    // they sorted earlier, which told the learner they had done work they had not.
    const state = await (await api("/learner/state")).json()
    const completedNames: string[] = (state.journey ?? [])
      .filter((s: { completed: boolean }) => s.completed)
      .map((s: { name: string }) => s.name)

    const pastNames = await page.locator('[data-journey-stop="past"]').evaluateAll(
      (nodes) => nodes.map((n) => n.querySelector("p")?.textContent?.trim() ?? ""))

    for (const name of pastNames) {
      expect(completedNames,
        `"${name}" is rendered as settled history but is not completed — the page may ` +
        `not credit the learner with work they did not do`).toContain(name)
    }

    // The named trap. The fixture skipped this path, and it sorts BEFORE the chapter,
    // so v1's positional split put it in the past reading "0 of N". If this assertion
    // ever passes trivially, the fixture stopped reproducing the bug — check it first.
    expect(skippedPath, "fixture must have identified a skipped path").not.toBe("")
    expect(pastNames,
      `"${skippedPath}" was never opened; it sorts before the chapter, so a positional ` +
      `split would show it as history. Past means COMPLETED.`).not.toContain(skippedPath)
  })

  test("CL-3: no Library counts leak into the narrative", async ({ page }) => {
    await openJourney(page)
    // SCOPE: FOLD 1 ONLY (ADR 0031 Am.3 R4). The explorer below legitimately shows
    // per-path counts and bars — there they are NAVIGATION METADATA, which is how a
    // learner chooses where to go next. In the story they were LMS language, and the
    // identity lines exist to replace them. Asserting this across the whole page would
    // forbid the explorer's own reason to exist; scoping it to the story keeps the law
    // exactly as strict as written, against the surface it was written for.
    const story = [
      await page.locator("[data-journey-chapter]").innerText(),
      ...(await page.locator('[data-journey-stop="past"]').allInnerTexts()),
      ...(await page.locator('[data-journey-stop="future"]').allInnerTexts()),
    ].join("\n")

    expect(story, 'the story must not render "N of M" counts — identity replaced them')
      .not.toMatch(/\b\d+\s+of\s+\d+\b/)
    expect(story, 'the story must not render "N / M" counts either')
      .not.toMatch(/\b\d+\s*\/\s*\d+\b/)
  })

  test("CL-7: every dot sits on the spine, and none covers text", async ({ page }) => {
    for (const vp of [{ width: 1440, height: 900 }, { width: 375, height: 667 }]) {
      await page.setViewportSize(vp)
      await openJourney(page)
      // WebKit keeps settling after the chapter appears; evaluating into a page that is
      // still navigating throws "Execution context was destroyed", which looks like a
      // geometry failure and is not one. Let it come to rest first.
      await page.waitForLoadState("networkidle")
      await page.locator("[data-explorer-path]").first().waitFor({ timeout: 25000 })

      const geo = await page.evaluate(() => {
        const centre = (e: Element) => { const r = e.getBoundingClientRect(); return (r.left + r.right) / 2 }
        const wrap = document.querySelector("[data-journey-chapter]")!.parentElement!
        // The spine and the dots: decorative spans with no text of their own.
        const spine = Array.from(wrap.children).find(
          (c) => c.tagName === "SPAN" && (c as HTMLElement).offsetHeight > 100) as HTMLElement
        const dots = Array.from(wrap.querySelectorAll("span")).filter((s) => {
          const r = s.getBoundingClientRect()
          return !s.textContent?.trim().replace("✓", "") && r.width > 3 && r.width < 40 && r.height > 3 && r.height < 40
        })
        const texts = Array.from(wrap.querySelectorAll("h1, p")).map((e) => {
          const r = e.getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top, b: r.bottom }
        })
        const overlaps = dots.filter((d) => {
          const r = d.getBoundingClientRect()
          return texts.some((x) => r.right > x.l && r.left < x.r && r.bottom > x.t && r.top < x.b)
        }).length
        return { spineX: spine ? centre(spine) : null, dotXs: dots.map(centre), overlaps, dotCount: dots.length }
      })

      expect(geo.spineX, "the spine must exist").not.toBeNull()
      expect(geo.dotCount, "there are dots to check").toBeGreaterThan(1)
      for (const x of geo.dotXs) {
        expect(Math.abs(x - geo.spineX!),
          `a dot is ${Math.round(Math.abs(x - geo.spineX!))}px off the spine at ${vp.width}px — ` +
          `the spine and the dots are positioned against different containers`).toBeLessThanOrEqual(1.5)
      }
      expect(geo.overlaps,
        `${geo.overlaps} dot(s) overlap text at ${vp.width}px — this is the collision that shipped`).toBe(0)
    }
  })

  test("CL-2: the chapter is above the fold on desktop and mobile", async ({ page }) => {
    for (const vp of [{ width: 1440, height: 900 }, { width: 375, height: 667 }]) {
      await page.setViewportSize(vp)
      await openJourney(page)
      await page.evaluate(() => window.scrollTo(0, 0))

      const box = await page.locator("[data-journey-chapter] h1").boundingBox()
      expect(box, `chapter heading must exist at ${vp.width}px`).not.toBeNull()
      expect(box!.y,
        `at ${vp.width}x${vp.height} the learner must SEE their current chapter without ` +
        `scrolling — hunting for the present is the regression this law exists to stop`)
        .toBeLessThan(vp.height)
    }
  })
})
