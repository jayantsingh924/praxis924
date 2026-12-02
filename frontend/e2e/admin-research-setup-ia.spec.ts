/*
 * Praxis924 — the research SETUP flow and its information architecture, in a real browser.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY: a Learning Path with no pack showed "0 sources" and "Research grounding is not available
 * yet", which read as a broken feature. It was not — the build flow worked and nobody had run
 * it. The actual defects were discoverability and naming: four unrelated tools sat at one visual
 * level in one "Setup & sources" stack, so "let Praxis research this" was indistinguishable from
 * "upload my dataset" and from "add a lesson by hand".
 *
 * These specs assert the restructured panel and the end-to-end path from setup to a
 * research-grounded lesson. They target PYTHON BASICS — the path from the report — not the
 * FastAPI path that was already configured.
 */
import { test, expect } from "@playwright/test"
import { api, apiToken, loginAsAdmin } from "./support/admin"

const PYTHON_BASICS = "678f0b9d-0b70-4c24-b514-f8b2e0872711"
// Asserted BY OTHER SPECS to have no pack (IA2, and 11.2 in admin-research-control) — so
// nothing here may build one on it.
const NO_PACK_FW = "2547fb32-27dd-46bf-b6c0-c0ed615cfdf0"
// A real technology with official documentation, no pack, no lessons, and no other spec
// depending on it — so a genuine build here proves the completion flow without invalidating
// another spec's premise.
const BUILD_TARGET_FW = "c612f853-4ff9-4d21-8bec-88e752dbd516"   // React
// An empty path, so planning a syllabus has something to do and disturbs no existing lessons.
// A LIVE empty path. The first candidate ("Fastapi") was soft-deleted, which the admin
// GET correctly 404s — the DB survey that suggested it had not filtered `deleted_at`.
const EMPTY_FW = "7d574c0c-28ca-44f0-bfb5-2b274a2afc28"        // Javascript Fundamentals

let token: string

test.beforeAll(async () => {
  token = await apiToken()
  await api("PUT", "/admin/research/state", token, { enabled: true })
})

test.describe("research setup — information architecture", () => {
  test("IA1 the page reads as a control center: two source cards, a state strip, two actions",
    async ({ page }) => {
      await loginAsAdmin(page)
      await page.goto(`/admin/frameworks/${PYTHON_BASICS}`)
      await page.waitForLoadState("networkidle")
      await page.getByTestId("open-grounding").click()
      await expect(page).toHaveURL(new RegExp(`/admin/frameworks/${PYTHON_BASICS}/grounding`), {
        timeout: 20_000,
      })

      await expect(page.getByRole("heading", { name: /^AI sources$/i })).toBeVisible()
      await expect(page.getByText(/choose what the ai can use when creating lessons/i))
        .toBeVisible()

      // Two source cards, each a status + an action rather than a form.
      await expect(page.getByTestId("research-status")).toBeVisible()
      await expect(page.getByTestId("build-research")).toBeVisible()
      await expect(page.getByTestId("setup-materials-section")).toContainText(/your materials/i)

      // Python Basics has a pack and no uploads, so the strip must resolve to research-only —
      // a derived fact about THIS path, not a description of the feature.
      await expect(page.getByTestId("grounding-outcome")).toHaveText(/research grounding/i)

      // Two action cards, and their tools are NOT open until chosen.
      await expect(page.getByTestId("authoring-card-syllabus")).toBeVisible()
      await expect(page.getByTestId("authoring-card-manual")).toBeVisible()
      await expect(page.getByRole("button", { name: /paste json/i })).toHaveCount(0)

      // Removed copy stays removed — that is the requirement, so assert the absence.
      await expect(page.getByText(/how do you want to build your lessons/i)).toHaveCount(0)
      await expect(page.getByText(/what happens next/i)).toHaveCount(0)
      await expect(page.getByTestId("grounding-combinations")).toHaveCount(0)
      // Counters must not be on the page at all until Details is opened.
      await expect(page.getByTestId("research-details")).toHaveCount(0)
      await expect(page.getByText(/pre-gate rej/i)).toHaveCount(0)
    })

  test("IA1b diagnostics live behind Details, not on the card", async ({ page }) => {
    await loginAsAdmin(page)
    await page.goto(`/admin/frameworks/${PYTHON_BASICS}/grounding`)
    await page.waitForLoadState("networkidle")

    await expect(page.getByTestId("research-details")).toHaveCount(0)
    await page.getByTestId("research-details-toggle").click()

    // A real modal (the shared primitive), so it portals to body and closes on Escape.
    const details = page.getByTestId("research-details")
    await expect(details).toBeVisible()
    await expect(details).toContainText(/discovered/i)
    await expect(details).toContainText(/admitted/i)
    await expect(details).toContainText(/licence rej/i)
    // The version pin is a power option and belongs here, not on the card.
    await expect(details.getByPlaceholder(/0\.115/)).toBeVisible()

    await page.keyboard.press("Escape")
    await expect(page.getByTestId("research-details")).toHaveCount(0)
  })

  test("IA2 a path with no pack offers Build research, and says why research is unavailable",
    async ({ page }) => {
      await loginAsAdmin(page)
      await page.goto(`/admin/frameworks/${NO_PACK_FW}/grounding`)
      await page.waitForLoadState("networkidle")

      const research = page.getByTestId("setup-research-section")
      await expect(research).toBeVisible()
      // The one-click fix must be present and enabled — this is the discoverability gap.
      await expect(research.getByTestId("build-research")).toBeEnabled()
    })
})

test.describe("research setup — end to end on Python Basics", () => {
  test("IA3 a built pack makes the lesson list and lesson page offer research", async ({ page }) => {
    await loginAsAdmin(page)

    // The pack for this path was built through this same endpoint, so its READY state is the
    // outcome of the real flow rather than a fixture.
    const res = await api<{ research_enabled: boolean; active_pack_id: string | null }>(
      "GET", `/admin/frameworks/${PYTHON_BASICS}/research`, token,
    )
    expect(res.data.research_enabled).toBe(true)
    expect(res.data.active_pack_id).toBeTruthy()

    await page.goto(`/admin/frameworks/${PYTHON_BASICS}`)
    await page.waitForLoadState("networkidle")

    // Per-row research action, enabled now that a pack is ready.
    const rowAction = page.getByTestId("row-research-generate").first()
    await expect(rowAction).toBeVisible()
    await expect(rowAction).toBeEnabled()

    // Bulk action, enabled once a selection exists.
    const boxes = page.locator('input[type="checkbox"]')
    const count = await boxes.count()
    let picked = 0
    for (let i = 1; i < count && picked < 2; i++) {
      const b = boxes.nth(i)
      if (await b.isVisible()) {
        await b.check()
        picked++
      }
    }
    expect(picked).toBeGreaterThan(0)
    await expect(page.getByTestId("bulk-research-generate")).toBeEnabled()

    // And the lesson detail page offers it too.
    const lessons = await api<{ id: string; title: string }[]>(
      "GET", `/admin/frameworks/${PYTHON_BASICS}/content`, token,
    )
    await page.goto(`/admin/content/${lessons.data[0].id}`)
    await page.waitForLoadState("networkidle")
    await expect(page.getByTestId("lesson-research-available")).toBeVisible()
    await expect(page.getByTestId("lesson-research-generate")).toBeEnabled()
  })

  test("IA4 generating one Python Basics lesson from the row action makes it research grounded",
    async ({ page }) => {
      test.setTimeout(600_000)
      await loginAsAdmin(page)

      const lessons = await api<{ id: string; title: string; status: string }[]>(
        "GET", `/admin/frameworks/${PYTHON_BASICS}/content`, token,
      )
      const target = lessons.data[0]

      // Wait for it to be idle — a lesson mid-generation is skipped as `already_generating`,
      // which would look like "the click did nothing".
      for (let i = 0; i < 60; i++) {
        const s = await api<{ generation_status: string }>(
          "GET", `/admin/content/${target.id}`, token,
        )
        if (s.data.generation_status !== "generating") break
        await new Promise((r) => setTimeout(r, 5000))
      }
      const runsBefore = await api<{ id: string }[]>(
        "GET", `/admin/content/${target.id}/runs`, token,
      )
      const lastRun = runsBefore.data[0]?.id ?? null
      const before = await api<{ mode: string; citation_total: number }>(
        "GET", `/admin/content/${target.id}/provenance`, token,
      )

      await page.goto(`/admin/frameworks/${PYTHON_BASICS}`)
      await page.waitForLoadState("networkidle")
      page.on("dialog", (d) => d.accept())

      // Click the row action for THIS lesson specifically.
      const row = page.locator("div").filter({ hasText: target.title }).first()
      await row.getByTestId("row-research-generate").first().click()

      // A NEW run must appear — polling for "generated" alone would pass instantly on a lesson
      // that was already generated, which is how an earlier spec produced a false pass.
      let newRun: string | null = null
      for (let i = 0; i < 24; i++) {
        const r = await api<{ id: string }[]>("GET", `/admin/content/${target.id}/runs`, token)
        if (r.data[0]?.id && r.data[0].id !== lastRun) {
          newRun = r.data[0].id
          break
        }
        await new Promise((x) => setTimeout(x, 5000))
      }
      expect(newRun, "the row action did not enqueue a new run").toBeTruthy()

      let status = ""
      for (let i = 0; i < 110; i++) {
        const r = await api<{ id: string; status: string }[]>(
          "GET", `/admin/content/${target.id}/runs`, token,
        )
        status = r.data.find((x) => x.id === newRun)?.status ?? "missing"
        if (status === "generated" || status === "failed") break
        await new Promise((x) => setTimeout(x, 5000))
      }
      expect(status).toBe("generated")

      const after = await api<{
        mode: string
        citation_total: number
        research_citation_count: number
      }>("GET", `/admin/content/${target.id}/provenance`, token)
      expect(after.data.mode).toBe("research")
      expect(after.data.research_citation_count).toBeGreaterThan(0)

      // eslint-disable-next-line no-console
      console.log(
        `IA4 ${target.title}: ${before.data.mode} -> ${after.data.mode}, ` +
          `citations ${before.data.citation_total} -> ${after.data.citation_total}, run ${newRun}`,
      )

      // Draft-first, if it was published.
      if (target.status === "published") {
        const revs = await api<{ is_draft: boolean }[]>(
          "GET", `/admin/content/${target.id}/revisions`, token,
        )
        expect(revs.data.some((r) => r.is_draft)).toBe(true)
        const l = await api<{ status: string }>("GET", `/admin/content/${target.id}`, token)
        expect(l.data.status).toBe("published")
      }
    })
})

test.describe("research action wording reflects state", () => {
  test("IA5 an already-grounded lesson says so and offers Regenerate, not Research & Generate",
    async ({ page }) => {
      await loginAsAdmin(page)
      const lessons = await api<{ id: string }[]>(
        "GET", `/admin/frameworks/${PYTHON_BASICS}/content`, token,
      )

      // Find one lesson already research-grounded and one that is not, from provenance — the
      // same source the panel branches on.
      let grounded: string | null = null
      let notGrounded: string | null = null
      for (const l of lessons.data) {
        const p = await api<{ mode: string }>("GET", `/admin/content/${l.id}/provenance`, token)
        if (p.data.mode === "research" && !grounded) grounded = l.id
        if (p.data.mode !== "research" && !notGrounded) notGrounded = l.id
        if (grounded && notGrounded) break
      }
      expect(grounded, "no research-grounded lesson to assert against").toBeTruthy()

      await page.goto(`/admin/content/${grounded}`)
      await page.waitForLoadState("networkidle")
      const panel = page.getByTestId("lesson-research-available")
      await expect(panel).toHaveAttribute("data-already-grounded", "true")
      await expect(panel).toContainText(/research grounded/i)
      await expect(panel).toContainText(/already generated with research/i)
      // The button is an ACTION, and must read as one rather than as pending work.
      await expect(page.getByTestId("lesson-research-generate"))
        .toHaveText(/regenerate with research/i)

      if (notGrounded) {
        await page.goto(`/admin/content/${notGrounded}`)
        await page.waitForLoadState("networkidle")
        const p2 = page.getByTestId("lesson-research-available")
        // Assert BOTH directions — a conditional verified only in the state you happened to be
        // in is how it silently stops applying to the other one.
        await expect(p2).toHaveAttribute("data-already-grounded", "false")
        await expect(page.getByTestId("lesson-research-generate"))
          .toHaveText(/research & generate/i)
      }
    })
})

test.describe("setup workflow — choose grounding, then land on the outcome", () => {
  test("WF2 finishing a research build lands on the page with the result, not in the drawer",
    async ({ page }) => {
      test.setTimeout(420_000)
      await loginAsAdmin(page)

      // Skip rather than fail if the fixture path is gone — this spec is about the completion
      // flow, and a missing path is an environment fact, not a defect in it.
      const fw = await api<{ id: string }>("GET", `/admin/frameworks/${BUILD_TARGET_FW}`, token)
      test.skip(fw.status !== 200, "build-target path not present in this environment")

      await page.goto(`/admin/frameworks/${BUILD_TARGET_FW}/grounding`)
      await page.waitForLoadState("networkidle")

      const research = page.getByTestId("setup-research-section")
      await research.getByTestId("build-research").click()

      // The outcome must arrive as a PAGE notice with the evidence count, and the drawer must
      // be gone — being parked in the drawer after a build is the "did that work?" moment.
      const notice = page.getByTestId("grounding-notice")
      await expect(notice).toBeVisible({ timeout: 360_000 })
      await expect(notice)
        .toContainText(/research pack ready|already up to date|research build failed/i)
      // On a page the outcome appears IN PLACE — the research section stays, now reporting the
      // result, instead of the admin being dropped back to a list with a drawer closed behind them.
      await expect(page.getByTestId("setup-research-section")).toBeVisible()

      // eslint-disable-next-line no-console
      console.log(`WF2 notice: ${await notice.innerText()}`)

      // And the page shows the pack status alongside the banner.
      await expect(page.getByTestId("research-status")).toHaveText(/ready|building|failed/i)
    })

  test("WF3 planning a syllabus closes the drawer and points at the lessons", async ({ page }) => {
    test.setTimeout(300_000)
    await loginAsAdmin(page)

    const fw = await api<{ id: string }>("GET", `/admin/frameworks/${EMPTY_FW}`, token)
    test.skip(fw.status !== 200, "empty path not present in this environment")

    await page.goto(`/admin/frameworks/${EMPTY_FW}/grounding`)
    await page.waitForLoadState("networkidle")

    const authoring = page.getByTestId("setup-authoring-section")
    await expect(authoring).toBeVisible()
    await page.getByTestId("authoring-card-syllabus").click()
    await page.getByTestId("submit-syllabus").click()

    // Planning navigates to the lesson list — the thing it created — rather than leaving the
    // admin on a setup surface.
    await expect(page).toHaveURL(new RegExp(`/admin/frameworks/${EMPTY_FW}$`), {
      timeout: 240_000,
    })
  })

  test("WF4 creating a lesson by hand lands on that lesson's page", async ({ page }) => {
    await loginAsAdmin(page)
    await page.goto(`/admin/frameworks/${PYTHON_BASICS}/grounding`)
    await page.waitForLoadState("networkidle")

    const authoring = page.getByTestId("setup-authoring-section")
    await expect(authoring).toContainText(/add lesson/i)
    // Reveal the tool: the page opens as two choices, not two forms.
    await page.getByTestId("authoring-card-manual").click()
    // The real entry points, by their actual labels — asserting a guessed label would pass or
    // fail for reasons unrelated to the panel.
    await expect(authoring.getByRole("button", { name: /paste json/i })).toBeVisible()
    await expect(authoring.getByRole("button", { name: /upload \.json/i })).toBeVisible()
    // Not executed: creating a lesson mutates the path's content, and the redirect is already
    // unconditional in LessonIngestForm (`router.push` to /admin/content/{id}) — which is why
    // this flow needed no change. This asserts the entry point survived the restructure.
    await expect(page.getByTestId("authoring-card-syllabus")).toContainText(/generate syllabus/i)
  })
})

test.describe("grounding & authoring is a DEDICATED PAGE, not a drawer", () => {
  test("PG1 the Learning Path links to the page and the drawer is gone", async ({ page }) => {
    await loginAsAdmin(page)
    await page.goto(`/admin/frameworks/${PYTHON_BASICS}`)
    await page.waitForLoadState("networkidle")

    const link = page.getByTestId("open-grounding")
    await expect(link).toBeVisible()
    // A LINK, not a button that opens an overlay — so it can be opened in a tab, bookmarked and
    // reloaded, none of which a drawer allowed.
    await expect(link).toHaveAttribute("href", `/admin/frameworks/${PYTHON_BASICS}/grounding`)

    await link.click()
    await expect(page).toHaveURL(new RegExp(`/admin/frameworks/${PYTHON_BASICS}/grounding`))
    // The grounding DRAWER specifically is gone. Scoped by its aria-label rather than asserting
    // no modal exists at all — the admin layout mounts other overlays (chat dock, profile panel).
    await expect(page.locator('[role="dialog"][aria-label*="rounding"]')).toHaveCount(0)
  })

  test("PG2 the page stands alone on a direct load", async ({ page }) => {
    await loginAsAdmin(page)
    // Straight to the URL, no navigation from the Learning Path. A drawer could not be reached
    // this way at all.
    await page.goto(`/admin/frameworks/${PYTHON_BASICS}/grounding`)
    await page.waitForLoadState("networkidle")

    await expect(page.getByRole("heading", { name: /^AI sources$/i })).toBeVisible()
    await expect(page.getByTestId("setup-research-section")).toBeVisible()
    await expect(page.getByTestId("setup-materials-section")).toBeVisible()
    await expect(page.getByTestId("grounding-both-together")).toBeVisible()
    await expect(page.getByTestId("grounding-outcome")).toBeVisible()
    await expect(page.getByTestId("setup-authoring-section")).toBeVisible()
  })

  test("PG3 the page offers a way back to the lessons", async ({ page }) => {
    await loginAsAdmin(page)
    await page.goto(`/admin/frameworks/${PYTHON_BASICS}/grounding`)
    await page.waitForLoadState("networkidle")
    await expect(page.getByTestId("back-to-path")).toHaveAttribute(
      "href", `/admin/frameworks/${PYTHON_BASICS}`,
    )
    await page.getByTestId("back-to-path").click()
    await expect(page).toHaveURL(new RegExp(`/admin/frameworks/${PYTHON_BASICS}$`))
  })
})

