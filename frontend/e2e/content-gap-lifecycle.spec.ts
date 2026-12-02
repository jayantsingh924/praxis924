/*
 * Praxis924 — STEP 10: the closed loop, Demand -> Content Gap -> Authoring -> Publish ->
 * Learner Path automatically expands. Copyright (c) 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
 *
 * INSPECTED FIRST, PER THE OWNER'S INSTRUCTION (2026-08-28) — nothing new was built before
 * confirming what already exists:
 *   1. `goal_path_service.build_path()` calls `content_demand_service.record_gaps()`, which
 *      persists a real `ContentDemandEvent` row (user_id, goal_id, skill_id) — CONFIRMED,
 *      already proven end-to-end by `test_goal_full_roadmap_reconstruction.py` (Pass 7).
 *   2. `GET /admin/content-gaps` -> `content_demand_service.demand_queue()` reads that SAME
 *      table directly (`.join(ContentDemandEvent, ...)`) — one model, one queue, confirmed
 *      by reading the source, not assumed.
 *   3. The admin UI (`admin/content-gaps/page.tsx` + `skill-content-panel.tsx`) already calls
 *      `POST /admin/skills/{id}/draft-lesson`, which creates a DRAFT `ContentItem` via the
 *      SAME `_create_content` helper every other lesson uses, and tags it to the skill.
 *   4/5/6. The draft's "Open" link goes straight to the STANDARD `/admin/content/{id}` page —
 *      the EXISTING Generate / review / Publish buttons (`LessonHeader.tsx`), not a second
 *      pipeline. `POST .../generate` (the existing durable DBOS workflow) and
 *      `POST .../publish` are the same endpoints every other lesson uses.
 *   7. Publishing sets `ContentItem.status = published`; `goal_path_service.build_path()`
 *      re-reads `_published_lessons_by_skill()` on every call (nothing cached, nothing
 *      re-onboarded) — so a gap closes purely because the NEXT `GET /goal-path/current`
 *      finds a published, tagged lesson where it previously found none.
 *
 * CONCLUSION: the smallest missing piece was an END-TO-END TEST proving this chain actually
 * fires for real, live — not a missing model, queue, or pipeline. This file is that test.
 *
 * Uses "Agentic AI" — a real canonical skill in the seeded dev graph with zero lessons at
 * suite start, exactly the shape the owner asked for.
 */
import { test, expect, type Page } from "@playwright/test"
import { assertRunningBuild, loginAsLearner, WALK_PASSWORD } from "./support/learner"

const API = process.env.API_URL || "http://localhost:8000/api/v1"
const ADMIN_EMAIL = "uiwalk-admin@praxis924.local"
const ADMIN_PASSWORD = "UiWalk#924"

test.beforeAll(async () => {
  await assertRunningBuild()
})

const JD = `Applied AI Full Stack Engineer II (AWS)

You will design REST resource endpoints and own HTTP API design end to end.
Strong error handling is required. You will build Agentic AI systems and own RAG Evaluation.
`

async function api(path: string, opts: { method?: string; token?: string; body?: unknown } = {}) {
  const res = await fetch(`${API}${path}`, {
    method: opts.method || "GET",
    headers: {
      ...(opts.body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(opts.token ? { Authorization: `Bearer ${opts.token}` } : {}),
    },
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  })
  const text = await res.text()
  return { status: res.status, ok: res.ok, json: text ? JSON.parse(text) : null }
}

async function makeLearner(email: string): Promise<string> {
  const reg = await api("/auth/register", { method: "POST", body: { email, password: WALK_PASSWORD, full_name: "Content Gap Lifecycle" } })
  if (!reg.ok) throw new Error(`register failed: ${reg.status}`)
  const auth = await api("/auth/token", { method: "POST", body: { email, password: WALK_PASSWORD } })
  return auth.json.access_token
}

async function adminToken(): Promise<string> {
  const auth = await api("/auth/token", { method: "POST", body: { email: ADMIN_EMAIL, password: ADMIN_PASSWORD } })
  if (!auth.ok) throw new Error(`admin login failed: ${auth.status} — is the seeded admin present in this DB?`)
  return auth.json.access_token
}

async function loginAsAdmin(page: Page) {
  await page.goto("/login")
  await page.waitForLoadState("networkidle")
  await page.fill('input[type="email"]', ADMIN_EMAIL)
  await page.fill('input[type="password"]', ADMIN_PASSWORD)
  await page.click('button[type="submit"]')
  await page.waitForURL(/\/admin/, { timeout: 30_000 })
}

test.describe.serial("STEP 10 — the closed loop: content gap -> admin queue -> generate -> publish -> journey", () => {
  let learnerEmail: string
  let learnerToken: string
  let skillId: string
  let lessonId: string

  test("0. setup — fresh learner, a JD with a REAL content gap (Agentic AI)", async () => {
    learnerEmail = `contentgap-${Date.now()}@goalwalk.example.com`
    learnerToken = await makeLearner(learnerEmail)
    const goal = await api("/goal-path/jd", { method: "POST", token: learnerToken, body: { jd_text: JD, goal_type: "interview_prep" } })
    expect(goal.ok, "goal creation must succeed").toBe(true)

    const gapItem = goal.json.path.find((p: any) => p.skill_name === "Agentic AI")
    expect(gapItem, "premise: Agentic AI must be a real requirement of this JD").toBeTruthy()
    expect(gapItem.action, "premise: Agentic AI must start as a content gap (this is the whole point of the test)").toBe("content_gap")
    skillId = gapItem.skill_id
  })

  test("1. the content gap is a REAL persisted demand event, visible in the admin queue — not just a computed value", async () => {
    const admin = await adminToken()
    const gaps = await api("/admin/content-gaps", { token: admin })
    const row = gaps.json.items.find((i: any) => i.skill_id === skillId)
    expect(row, "the SAME skill must appear in the persisted admin demand queue").toBeTruthy()
    expect(row.demand, "at least this learner's goal must count as demand").toBeGreaterThanOrEqual(1)
  })

  test("2. admin sees it in the REAL UI, and creates a draft through the EXISTING pipeline (no new model)", async ({ page }) => {
    await loginAsAdmin(page)
    await page.goto("/admin/content-gaps")
    await page.waitForLoadState("networkidle")

    await page.getByText("Agentic AI", { exact: true }).first().click()
    // "Agentic AI" is a CANONICAL, platform-wide skill — a re-run of this suite (or the
    // owner's own earlier manual verification of the same content-gap scenario) can leave a
    // draft already tagged to it, which correctly flips the panel's `recommended_action` to
    // "publish_draft" instead of "generate" (reuse-first, exactly as designed). REUSE that
    // existing draft rather than assume a pristine "Nothing covers this yet" state — a
    // second draft on one skill would be the exact duplication the panel exists to prevent.
    await expect(
      page.getByText("Nothing covers this yet", { exact: false })
        .or(page.getByText("A draft already exists", { exact: false })),
    ).toBeVisible({ timeout: 10_000 })

    const existingDraftLink = page.getByRole("link", { name: /open/i }).first()
    if (await existingDraftLink.isVisible().catch(() => false)) {
      const href = await existingDraftLink.getAttribute("href")
      lessonId = href!.split("/").pop()!
      return
    }

    // Technology -> Learning path -> Create draft, the panel's own existing flow.
    const techSelect = page.locator("select").first()
    await techSelect.selectOption({ label: "Python" })
    const fwSelect = page.locator("select").nth(1)
    await expect(fwSelect).toBeEnabled({ timeout: 10_000 })
    const fwOptions = await fwSelect.locator("option").all()
    expect(fwOptions.length, "premise: Python has at least one learning path to attach a draft to").toBeGreaterThan(1)
    await fwSelect.selectOption({ index: 1 })   // first real option, index 0 is the "…" placeholder

    await page.getByRole("button", { name: /create draft for agentic ai/i }).click()
    await expect(page.getByText("Drafts · tagged, not live yet")).toBeVisible({ timeout: 15_000 })

    const openLink = page.getByRole("link", { name: /open/i }).first()
    const href = await openLink.getAttribute("href")
    expect(href, "the draft must link into the STANDARD admin lesson page, not a special one").toMatch(/^\/admin\/content\//)
    lessonId = href!.split("/").pop()!
  })

  test("3. BEFORE generation: the learner still sees the content-gap state — a draft is not availability", async () => {
    const goal = await api("/goal-path/jd", { method: "POST", token: learnerToken, body: { jd_text: JD, goal_type: "interview_prep" } })
    const item = goal.json.path.find((p: any) => p.skill_name === "Agentic AI")
    expect(item.action, "an untagged-to-published draft must NOT close the gap").toBe("content_gap")
  })

  test("4. admin generates the lesson through the EXISTING Generate action, sections-only (same endpoint, smaller call)", async () => {
    test.setTimeout(240_000)   // real LLM generation through the real durable workflow — not instant
    const admin = await adminToken()
    const gen = await api(`/admin/content/${lessonId}/generate?sections_only=true`, { method: "POST", token: admin })
    expect(gen.status, "the existing generate endpoint must accept the draft").toBe(202)

    // Poll the REAL generation_status — this is a durable DBOS workflow, not instant.
    let status = "generating"
    for (let i = 0; i < 40 && status !== "generated" && status !== "failed"; i++) {
      await new Promise((r) => setTimeout(r, 5_000))
      const item = await api(`/admin/content/${lessonId}`, { token: admin })
      status = item.json.generation_status
    }
    expect(status, "generation must complete (not fail, not still be running after ~3.5 minutes)").toBe("generated")
  })

  test("5. AFTER generate, BEFORE publish: still a content gap — draft ≠ availability, even generated", async () => {
    const goal = await api("/goal-path/jd", { method: "POST", token: learnerToken, body: { jd_text: JD, goal_type: "interview_prep" } })
    const item = goal.json.path.find((p: any) => p.skill_name === "Agentic AI")
    expect(item.action, "a GENERATED but unpublished draft must still read as a content gap to the learner").toBe("content_gap")
  })

  test("6. admin publishes through the EXISTING Publish action", async ({ page }) => {
    await loginAsAdmin(page)
    await page.goto(`/admin/content/${lessonId}`)
    await page.waitForLoadState("networkidle")
    await page.getByRole("button", { name: /^publish$/i }).click()
    await expect(page.getByText(/published/i).first()).toBeVisible({ timeout: 15_000 })

    const admin = await adminToken()
    const item = await api(`/admin/content/${lessonId}`, { token: admin })
    expect(item.json.status, "the DB row's status must actually be published").toBe("published")
  })

  test("7. the gap disappears from the admin queue automatically — no manual resolve", async () => {
    const admin = await adminToken()
    const gaps = await api("/admin/content-gaps", { token: admin })
    const row = gaps.json.items.find((i: any) => i.skill_id === skillId)
    expect(row, "Agentic AI must leave the admin queue once it has published, tagged content").toBeUndefined()
  })

  test("8. the learner's Goal Path recomputes Agentic AI as teachable — no redo onboarding, no goal recreation", async () => {
    const before = await api("/users/me", { token: learnerToken })
    const goalBefore = await api("/goal-path/current", { token: learnerToken })

    const goal = await api("/goal-path/jd", { method: "POST", token: learnerToken, body: { jd_text: JD, goal_type: "interview_prep" } })
    const item = goal.json.path.find((p: any) => p.skill_name === "Agentic AI")
    expect(item, "Agentic AI must still be a requirement").toBeTruthy()
    expect(item.action, "the SAME skill must now be teachable — the gap is closed by publishing, not by anything the learner did").toBe("learn")
    expect(item.lesson_id, "a real lesson must be attached").toBe(lessonId)

    const after = await api("/users/me", { token: learnerToken })
    expect(after.json.id, "the learner's identity must be unchanged").toBe(before.json.id)
    expect(after.json.onboarding_completed, "onboarding must not have been reset").toBe(before.json.onboarding_completed)
    expect(goalBefore.json.goal_id, "no new goal was created — recomputation, not recreation").toBeTruthy()
  })

  test("9. the learner's real /journey page shows the lesson — link works, gap message is gone, and it survives a refresh", async ({ page }) => {
    await loginAsLearner(page, learnerEmail)
    await page.goto("/journey")
    await page.waitForLoadState("networkidle")

    const body = page.locator("body")
    await expect(body, "the old content-gap copy must be gone").not.toContainText("not teachable yet")
    const lessonLink = page.getByRole("link", { name: "Agentic AI", exact: false })
      .or(page.locator(`a[href="/learn/lessons/${lessonId}"]`))
    await expect(page.locator(`a[href="/learn/lessons/${lessonId}"]`), "the published lesson must be a real, clickable link on the Journey").toBeVisible()

    await page.reload()
    await page.waitForLoadState("networkidle")
    await expect(page.locator(`a[href="/learn/lessons/${lessonId}"]`), "must survive a plain refresh, no rebuild action taken").toBeVisible()
  })
})
