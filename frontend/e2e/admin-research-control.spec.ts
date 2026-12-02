/*
 * Praxis924 — admin research control, real-browser verification.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY A BROWSER SPEC AND NOT JUST API TESTS: the gap this change closes IS the product
 * surface. Research worked end-to-end at the API level for days while the console gave an
 * admin no way to turn it on and no way to tell why a lesson was not grounded — which read as
 * a broken feature. Asserting the endpoints again would re-prove the part that already worked.
 *
 * These specs drive the real admin console against the running stack.
 */
import { test, expect, type Page } from "@playwright/test"
import { api, apiToken, loginAsAdmin } from "./support/admin"

// The one Learning Path on this instance that has a research pack, and one that has none.
// Both are real: the "no pack" case is the majority state (24 of 25 paths) and is exactly
// where the dead end used to be.
const PACK_FW = "9cf398d4-531e-49d8-974d-24698d9dd899"
const NO_PACK_FW = "2547fb32-27dd-46bf-b6c0-c0ed615cfdf0"
// Carries the Phase 2 acceptance evidence. Regenerating it would replace those citations
// (they are rewritten wholesale per run), so no spec here may target it.
const PHASE2_LESSON = "aae287a3-2321-4d39-8f18-6e4c669668b4"

let token: string

interface LessonRow { id: string; title: string; status: string }

test.beforeAll(async () => {
  token = await apiToken()
})

/** Restore the platform switch after each spec, so one failing test cannot leave the
 *  platform in a state that makes the next one fail for the wrong reason. */
test.afterEach(async () => {
  await api("PUT", "/admin/research/state", token, { enabled: true })
})

async function lessonsOf(fwId: string): Promise<LessonRow[]> {
  const { data } = await api<LessonRow[]>("GET", `/admin/frameworks/${fwId}/content`, token)
  return data
}

async function setResearch(enabled: boolean) {
  await api("PUT", "/admin/research/state", token, { enabled })
}

async function openLesson(page: Page, lessonId: string) {
  await page.goto(`/admin/content/${lessonId}`)
  await page.waitForLoadState("networkidle")
}

test.describe("research control — admin console", () => {
  test("11.1 the settings page shows the resolved state and toggles it", async ({ page }) => {
    await loginAsAdmin(page)
    await setResearch(false)

    await page.goto("/admin/settings")
    await page.waitForLoadState("networkidle")

    const control = page.getByTestId("research-control")
    await expect(control).toBeVisible()
    await expect(page.getByTestId("research-resolved-state")).toHaveText(/inactive/i)
    await expect(page.getByTestId("research-stored-setting")).toHaveText("false")
    await expect(page.getByTestId("research-reason")).toHaveText("platform_disabled")

    // Turn it on FROM THE UI — the whole point of this change.
    await page.getByTestId("research-toggle").click()
    await expect(page.getByTestId("research-resolved-state")).toHaveText(/active/i, {
      timeout: 15_000,
    })
    await expect(page.getByTestId("research-stored-setting")).toHaveText("true")
    await expect(page.getByTestId("research-reason")).toHaveText("active")

    // And it PERSISTS — a toggle that only changes local state would pass every assertion
    // above and still leave generation ungrounded.
    await page.reload()
    await page.waitForLoadState("networkidle")
    await expect(page.getByTestId("research-stored-setting")).toHaveText("true")
  })

  test("11.2 a lesson with no pack is actionable, not a dead end", async ({ page }) => {
    await loginAsAdmin(page)
    await setResearch(true)

    const lessons = await lessonsOf(NO_PACK_FW)
    expect(lessons.length).toBeGreaterThan(0)
    await openLesson(page, lessons[0].id)

    const panel = page.getByTestId("lesson-research-unavailable")
    await expect(panel).toBeVisible()
    // It must say WHY. "No research option rendered" is the failure mode being fixed.
    await expect(page.getByTestId("lesson-research-reason")).toContainText(/no research pack/i)
    // And offer a way forward that lands on that path's research controls.
    const link = page.getByTestId("lesson-research-setup-link")
    await expect(link).toBeVisible()
    await expect(link).toHaveAttribute("href", new RegExp(`/admin/frameworks/${NO_PACK_FW}`))

    // Standard generation must remain available — research being absent may not block authoring.
    await expect(page.getByRole("button", { name: /generate|regenerate/i }).first()).toBeVisible()

    // Following the link reaches the research controls.
    await link.click()
    await expect(page).toHaveURL(new RegExp(`/admin/frameworks/${NO_PACK_FW}`), {
      timeout: 20_000,
    })
  })

  test("11.3 a lesson with a ready pack offers both actions", async ({ page }) => {
    await loginAsAdmin(page)
    await setResearch(true)

    const lessons = await lessonsOf(PACK_FW)
    const target = lessons.find((l) => l.id !== PHASE2_LESSON)!
    await openLesson(page, target.id)

    await expect(page.getByTestId("lesson-research-available")).toBeVisible()
    await expect(page.getByTestId("lesson-research-generate")).toBeVisible()
    // The pack version is named, so an admin knows what they are grounding in.
    await expect(page.getByTestId("lesson-research-available")).toContainText("0.115")
    // Standard generation is still offered alongside it.
    await expect(page.getByRole("button", { name: /generate|regenerate/i }).first()).toBeVisible()
  })

  test("11.6 research OFF falls back with no dead end and no research claim", async ({ page }) => {
    await loginAsAdmin(page)
    await setResearch(false)

    const lessons = await lessonsOf(PACK_FW)
    const target = lessons.find((l) => l.id !== PHASE2_LESSON)!
    await openLesson(page, target.id)

    // Even on the path that HAS a pack, the research action must not be offered while the
    // platform is off — and it must say so rather than vanishing.
    await expect(page.getByTestId("lesson-research-unavailable")).toBeVisible()
    await expect(page.getByTestId("lesson-research-reason")).toContainText(/turned off/i)
    await expect(page.getByTestId("lesson-research-generate")).toHaveCount(0)
    await expect(page.getByRole("button", { name: /generate|regenerate/i }).first()).toBeVisible()
  })

  test("11.5 multiple lessons can be research-generated from the toolbar", async ({ page }) => {
    await loginAsAdmin(page)
    await setResearch(true)

    await page.goto(`/admin/frameworks/${PACK_FW}`)
    await page.waitForLoadState("networkidle")

    // Select two lessons via their real row checkboxes.
    const rowBoxes = page.locator('input[type="checkbox"]')
    const count = await rowBoxes.count()
    expect(count).toBeGreaterThan(2)
    let picked = 0
    for (let i = 1; i < count && picked < 2; i++) {
      const box = rowBoxes.nth(i)
      if (await box.isVisible()) {
        await box.check()
        picked++
      }
    }
    expect(picked).toBe(2)

    const bulkResearch = page.getByTestId("bulk-research-generate")
    await expect(bulkResearch).toBeVisible()
    await expect(bulkResearch).toBeEnabled()
  })

  test("11.5b the bulk research action is disabled and explained without a pack", async ({
    page,
  }) => {
    await loginAsAdmin(page)
    await setResearch(true)

    await page.goto(`/admin/frameworks/${NO_PACK_FW}`)
    await page.waitForLoadState("networkidle")

    const rowBoxes = page.locator('input[type="checkbox"]')
    const count = await rowBoxes.count()
    let picked = 0
    for (let i = 1; i < count && picked < 1; i++) {
      const box = rowBoxes.nth(i)
      if (await box.isVisible()) {
        await box.check()
        picked++
      }
    }
    test.skip(picked === 0, "no selectable lesson rows in this path")

    const bulkResearch = page.getByTestId("bulk-research-generate")
    await expect(bulkResearch).toBeVisible()
    // Disabled AND explained. A greyed button with no reason is the same dead end in miniature.
    await expect(bulkResearch).toBeDisabled()
    await expect(bulkResearch).toHaveAttribute("title", /no research pack|not available/i)
  })

  test("11.4 driving research generation from the UI yields the badge and citations", async ({
    page,
  }) => {
    // A full lesson generation is ~40-50 LLM calls; this is the only slow spec here.
    test.setTimeout(360_000)
    await loginAsAdmin(page)
    await setResearch(true)

    const lessons = await lessonsOf(PACK_FW)
    // The LAST lesson of the path, so this spec never collides with the ones the API-level
    // verification used, and never touches the Phase 2 evidence lesson.
    const target = lessons.filter((l) => l.id !== PHASE2_LESSON).slice(-1)[0]
    const wasPublished = target.status === "published"

    const before = await api<{ mode: string; citation_total: number }>(
      "GET", `/admin/content/${target.id}/provenance`, token,
    )

    await openLesson(page, target.id)
    await page.getByTestId("lesson-research-generate").click()

    // Wait for the badge to appear in the UI — not for an API field. The badge is the thing
    // an admin actually reads, and it is what was missing.
    await expect(page.getByText(/research grounded/i).first()).toBeVisible({ timeout: 300_000 })

    // Citations must be visible in the console too, not merely stored.
    const grounding = page.getByTestId("grounding-inactive-reason")
    await expect(grounding).toHaveCount(0)
    await expect(page.getByText(/research citation/i).first()).toBeVisible()

    // Wait for the RUN to finish before asserting anything written at the end of it.
    let genStatus = ""
    for (let i = 0; i < 60; i++) {
      const s = await api<{ generation_status: string }>(
        "GET", `/admin/content/${target.id}`, token,
      )
      genStatus = s.data.generation_status
      if (genStatus === "generated" || genStatus === "failed") break
      await new Promise((r) => setTimeout(r, 5000))
    }
    expect(genStatus).toBe("generated")

    const after = await api<{
      mode: string
      citation_total: number
      research_citation_count: number
      pinned_versions: string[]
    }>("GET", `/admin/content/${target.id}/provenance`, token)
    expect(after.data.mode).toBe("research")
    expect(after.data.research_citation_count).toBeGreaterThan(0)
    expect(after.data.pinned_versions).toContain("0.115")

    // 11.7 — published content untouched, a draft created.
    if (wasPublished) {
      const revs = await api<{ is_draft: boolean }[]>(
        "GET", `/admin/content/${target.id}/revisions`, token,
      )
      expect(revs.data.some((r) => r.is_draft)).toBe(true)
      const lesson = await api<{ status: string }>("GET", `/admin/content/${target.id}`, token)
      expect(lesson.data.status).toBe("published")
    }

    // eslint-disable-next-line no-console
    console.log(
      `11.4 ${target.title}: mode ${before.data.mode} -> ${after.data.mode}, ` +
        `citations ${before.data.citation_total} -> ${after.data.citation_total}`,
    )
  })

  test("11.5c executing Research & Generate Selected gives each lesson its own citations",
    async ({ page }) => {
      // Two full generations, ~40-50 LLM calls each.
      test.setTimeout(600_000)
      await loginAsAdmin(page)
      await setResearch(true)

      const lessons = await lessonsOf(PACK_FW)
      // The LAST two, and never PHASE2_LESSON. Selecting rows by index previously picked up
      // whichever lesson happened to sit at that position — including the Phase 2 evidence
      // lesson this file is explicitly forbidden to regenerate. Targets are chosen by identity
      // and then checked by their accessible label, so position cannot betray the exclusion.
      const targets = lessons.filter((l) => l.id !== PHASE2_LESSON).slice(-2)
      expect(targets).toHaveLength(2)
      expect(targets.map((t) => t.id)).not.toContain(PHASE2_LESSON)

      // A lesson mid-generation is skipped by the batch endpoint (`already_generating`), which
      // would look like "the click did nothing". Wait for both to be idle first.
      for (let i = 0; i < 60; i++) {
        const st = await Promise.all(
          targets.map(async (t) => {
            const r = await api<{ generation_status: string }>(
              "GET", `/admin/content/${t.id}`, token,
            )
            return r.data.generation_status
          }),
        )
        if (st.every((x) => x !== "generating")) break
        await new Promise((r) => setTimeout(r, 5000))
      }

      const before = await Promise.all(
        targets.map((t) =>
          api<{ mode: string; citation_total: number }>(
            "GET", `/admin/content/${t.id}/provenance`, token,
          ),
        ),
      )
      // Record the CURRENT latest run id per lesson. Polling for
      // `generation_status === "generated"` is not enough: these lessons are already
      // generated from earlier specs, so that poll exits instantly and the whole test passes
      // on pre-existing state without the batch having run at all. Observed: a two-lesson
      // "full generation" completing in 6.7s. A NEW run id is the only honest signal.
      const runIdBefore = await Promise.all(
        targets.map(async (t) => {
          const r = await api<{ id: string }[]>("GET", `/admin/content/${t.id}/runs`, token)
          return r.data[0]?.id ?? null
        }),
      )

      await page.goto(`/admin/frameworks/${PACK_FW}`)
      await page.waitForLoadState("networkidle")

      // Published lessons trigger the regenerate confirmation — the SAME guard bulk generate
      // uses. Accepting it here is part of asserting the guard is still in place.
      page.on("dialog", (d) => d.accept())

      // Check the two rows BY NAME, so the selection is exactly the two intended lessons.
      for (const t of targets) {
        const box = page.getByRole("checkbox", { name: `Select ${t.title}` })
        await expect(box).toBeVisible()
        await box.check()
      }

      await page.getByTestId("bulk-research-generate").click()

      // Wait for BOTH runs, polling the API — the list view does not surface per-lesson
      // completion reliably enough to assert on.
      const ids = targets.map((t) => t.id)

      // 1) a NEW run must appear for each lesson — proof the click actually enqueued work.
      let newRuns: (string | null)[] = []
      for (let i = 0; i < 24; i++) {
        newRuns = await Promise.all(
          ids.map(async (id) => {
            const r = await api<{ id: string }[]>("GET", `/admin/content/${id}/runs`, token)
            return r.data[0]?.id ?? null
          }),
        )
        if (newRuns.every((r, j) => r && r !== runIdBefore[j])) break
        await new Promise((r) => setTimeout(r, 5000))
      }
      newRuns.forEach((r, j) => {
        expect(r, `lesson ${ids[j]} did not get a NEW generation run`).not.toBe(runIdBefore[j])
        expect(r).toBeTruthy()
      })

      // 2) and each NEW run must finish.
      let states: string[] = []
      for (let i = 0; i < 110; i++) {
        states = await Promise.all(
          newRuns.map(async (runId, j) => {
            const r = await api<{ id: string; status: string }[]>(
              "GET", `/admin/content/${ids[j]}/runs`, token,
            )
            return r.data.find((x) => x.id === runId)?.status ?? "missing"
          }),
        )
        if (states.every((s) => s === "generated" || s === "failed")) break
        await new Promise((r) => setTimeout(r, 5000))
      }
      // eslint-disable-next-line no-console
      console.log(`11.5c new runs ${newRuns.join(", ")} -> states ${states.join(", ")}`)
      expect(states.every((s) => s === "generated")).toBe(true)

      // Each lesson must carry ITS OWN evidence — the point of one run per lesson.
      const after = await Promise.all(
        ids.map((id) =>
          api<{
            mode: string
            citation_total: number
            research_citation_count: number
            evidence_chunk_count: number
          }>("GET", `/admin/content/${id}/provenance`, token),
        ),
      )
      after.forEach((a, i) => {
        expect(a.data.mode).toBe("research")
        expect(a.data.research_citation_count).toBeGreaterThan(0)
        // eslint-disable-next-line no-console
        console.log(
          `11.5c ${targets[i].title}: ${before[i].data.mode} -> ${a.data.mode}, ` +
            `citations ${before[i].data.citation_total} -> ${a.data.citation_total}, ` +
            `chunks ${a.data.evidence_chunk_count}`,
        )
      })

      // Drafts created, published content untouched.
      for (const t of targets) {
        if (t.status === "published") {
          const revs = await api<{ is_draft: boolean }[]>(
            "GET", `/admin/content/${t.id}/revisions`, token,
          )
          expect(revs.data.some((r) => r.is_draft)).toBe(true)
          const l = await api<{ status: string }>("GET", `/admin/content/${t.id}`, token)
          expect(l.data.status).toBe("published")
        }
      }
    })
})
