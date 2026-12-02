/*
 * Praxis924 — C4 domain drag-and-drop, real-browser verification.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * These specs arrange their own throwaway domains through the API so they never
 * disturb the shared Phase 3 fixtures, and clean up afterwards.
 */
import { test, expect, type Page } from "@playwright/test"
import { api, apiToken, loginAsAdmin } from "./support/admin"
import { createCatalogue, destroyCatalogue, sweepStaleFixtures, type CatalogueFixture } from "./support/fixtures"

/**
 * Desktop only. These drive `page.mouse`, which exercises the PointerSensor.
 * The TouchSensor's press-and-hold activation cannot be reproduced with
 * Playwright's touchscreen API (it exposes taps, not sustained drags), so touch
 * drag remains a MANUAL check on a real tablet — it is not covered here, and
 * pretending otherwise would be worse than the gap.
 */
test.skip(({ isMobile }) => isMobile === true, "pointer-driven drag; touch drag is verified manually")

let techId: string
let token: string
const created: string[] = []

interface DomainOut { id: string; name: string; parent_domain_id: string | null; order_index: number }
interface FrameworkOut { id: string; name: string; domain_id: string | null }

let fixture: CatalogueFixture | null = null

test.beforeAll(async () => {
  token = await apiToken()
  await sweepStaleFixtures(token)
  fixture = await createCatalogue(token, "dnd")
  techId = fixture.technology.id
})

test.afterAll(async () => {
  // One delete: the technology cascades to every domain and framework this file
  // made. Per-domain cleanup used to fail whenever a domain gained a child during
  // a test, which is how hundreds of orphans accumulated in dev.
  await destroyCatalogue(token, fixture)
})

async function makeDomain(name: string): Promise<DomainOut> {
  const { data } = await api<DomainOut>(
    "POST", `/admin/technologies/${techId}/domains`, token,
    { name, kind: "specialization" },
  )
  created.push(data.id)
  return data
}

async function getDomains(): Promise<DomainOut[]> {
  const { data } = await api<DomainOut[]>("GET", `/admin/technologies/${techId}/domains/all`, token)
  return data
}

/**
 * dnd-kit listens to pointer events and requires the activation distance to be
 * exceeded before a drag starts, so Playwright's `dragTo` is not enough — the
 * gesture has to be driven step by step.
 *
 * It also auto-scrolls while dragging near a viewport edge (correct for a long
 * tree: a real user sees the scroll and adjusts). That invalidates any bounding
 * box measured beforehand — observed dropping onto a domain 157px away from the
 * intended one. So the target is re-measured after each move until it stops
 * shifting, and the hovered row is confirmed to be the intended one before the
 * mouse is released.
 */
async function dragOnto(
  page: Page,
  handleLabel: string,
  targetText: string,
  /** Which band of the target row to aim at: centre nests, edges reposition. */
  zone: "inside" | "before" | "after" = "inside",
) {
  const handle = page.getByRole("button", { name: handleLabel })
  // Measure the ROW, not the text span inside it — the drop bands are fractions
  // of the row's height, and the text box is both shorter and offset.
  const target = page.locator("[data-domain-row]").filter({ hasText: targetText }).first()

  await handle.scrollIntoViewIfNeeded()
  const from = await handle.boundingBox()
  if (!from) throw new Error(`no drag handle: ${handleLabel}`)

  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2)
  await page.mouse.down()
  // Exceed the 6px activation distance to start the drag.
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2 + 14, { steps: 4 })

  // Chase the target until auto-scroll settles.
  let last = -1
  for (let i = 0; i < 8; i++) {
    const to = await target.boundingBox()
    if (!to) throw new Error(`no drop target: ${targetText}`)
    const bandY =
      zone === "inside" ? to.height / 2 : zone === "before" ? to.height * 0.12 : to.height * 0.88
    await page.mouse.move(to.x + 80, to.y + bandY, { steps: 6 })
    await page.waitForTimeout(140)
    const settled = await target.boundingBox()
    if (settled && Math.abs(settled.y - to.y) < 2 && Math.abs(to.y - last) < 2) break
    last = to.y
  }

  return {
    /** Assert the row under the pointer really is the intended one, then release. */
    drop: async (expectedState: "valid" | "current-parent" | "invalid" = "valid") => {
      const hovered = page.locator(`[data-drop-state="${expectedState}"]`)
      await expect(hovered).toContainText(targetText, { timeout: 5_000 })
      if (expectedState === "valid") {
        // Confirm the gesture was read as the intended one before committing.
        await expect(page.locator(`[data-drop-zone="${zone}"]`)).toHaveCount(1)
      }
      await page.mouse.up()
      await page.waitForTimeout(700)
    },
    target,
  }
}

test.beforeEach(async ({ page }) => {
  await loginAsAdmin(page)
})

test("re-parents a domain by dragging it onto another domain", async ({ page }) => {
  const parent = await makeDomain(`DnD Parent ${Date.now()}`)
  const child = await makeDomain(`DnD Child ${Date.now()}`)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  const { drop } = await dragOnto(page, `Drag ${child.name}`, parent.name)
  await drop()

  const after = (await getDomains()).find((d) => d.id === child.id)
  expect(after?.parent_domain_id, "child should now sit under the drag target").toBe(parent.id)
})

test("reorders siblings when dropped on a row edge rather than its centre", async ({ page }) => {
  // Two siblings, created in a known order.
  const first = await makeDomain(`DnD Ord A ${Date.now()}`)
  const second = await makeDomain(`DnD Ord B ${Date.now()}`)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  // Aim at the TOP edge of `first` — the same drop that would nest if it landed
  // in the centre band.
  const { drop } = await dragOnto(page, `Drag ${second.name}`, first.name, "before")
  await drop()

  const after = await getDomains()
  const a = after.find((d) => d.id === first.id)!
  const b = after.find((d) => d.id === second.id)!
  expect(b.parent_domain_id, "an edge drop must not nest").toBeNull()
  expect(b.order_index, "dragged domain should now sort before its sibling")
    .toBeLessThan(a.order_index)
})

test("moves a learning path into another domain by dragging it", async ({ page }) => {
  const home = await makeDomain(`DnD Home ${Date.now()}`)
  const dest = await makeDomain(`DnD Dest ${Date.now()}`)

  const { data: fw } = await api<FrameworkOut>(
    "POST", `/admin/domains/${home.id}/frameworks`, token, { name: `DnD Path ${Date.now()}` },
  )

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()
  await expect(page.getByText(fw.name, { exact: true }).first()).toBeVisible()

  const { drop } = await dragOnto(page, `Drag ${fw.name}`, dest.name)
  await drop()

  const { data: moved } = await api<FrameworkOut>("GET", `/admin/frameworks/${fw.id}`, token)
  expect(moved.domain_id, "learning path should have moved to the drop target").toBe(dest.id)

  await api("DELETE", `/admin/frameworks/${fw.id}`, token).catch(() => undefined)
})

test("a D9-invalid target is marked invalid mid-drag and rejects the drop", async ({ page }) => {
  // Core holds learning paths, so it cannot also take sub-domains.
  const loose = await makeDomain(`DnD Loose ${Date.now()}`)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  const { drop } = await dragOnto(page, `Drag ${loose.name}`, "Core")

  // The row advertises its verdict while hovered, before any request is made.
  await drop("invalid")

  const after = (await getDomains()).find((d) => d.id === loose.id)
  expect(after?.parent_domain_id, "an invalid drop must not move anything").toBeNull()
})

test("dragging onto the current parent is a no-op, not an error", async ({ page }) => {
  const parent = await makeDomain(`DnD Stay ${Date.now()}`)
  const { data: child } = await api<DomainOut>(
    "POST", `/admin/domains/${parent.id}/domains`, token, { name: `DnD Stayer ${Date.now()}` },
  )
  created.push(child.id)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  const { drop } = await dragOnto(page, `Drag ${child.name}`, parent.name)
  await drop("current-parent")

  const after = (await getDomains()).find((d) => d.id === child.id)
  expect(after?.parent_domain_id).toBe(parent.id)
  // No error banner should have appeared.
  await expect(page.getByText(/Failed to/i)).toHaveCount(0)
})

test("every draggable row exposes a labelled drag handle", async ({ page }) => {
  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  // Handles are the only drag affordance, so they must be reachable by name —
  // an unlabelled icon button is unusable with a screen reader or keyboard.
  await expect(page.getByRole("button", { name: "Drag Core" })).toBeVisible()
  await expect(page.getByRole("button", { name: "Drag Evaluation" })).toBeVisible()
})

test("a nested domain can always be promoted back to the top level", async ({ page }) => {
  // The trap this covers: dragging could nest a domain, but un-nesting by drag
  // means hitting a small edge band on an auto-scrolling row. A user hit exactly
  // that, could not get the domain back out, and deleted the whole technology.
  // Nesting must never be a one-way door.
  const parent = await makeDomain(`Promote Parent ${Date.now()}`)
  const { data: child } = await api<DomainOut>(
    "POST", `/admin/domains/${parent.id}/domains`, token, { name: `Promote Child ${Date.now()}` },
  )
  created.push(child.id)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  const row = page.locator("[data-domain-row]").filter({ hasText: child.name }).first()
  await row.hover()
  await row.getByRole("button", { name: `Move ${child.name} to top level` }).click()

  await expect
    .poll(async () => (await getDomains()).find((d) => d.id === child.id)?.parent_domain_id, {
      timeout: 10_000,
    })
    .toBeNull()
})

test("a top-level domain offers no promote action", async ({ page }) => {
  const top = await makeDomain(`Promote TopLevel ${Date.now()}`)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  const row = page.locator("[data-domain-row]").filter({ hasText: top.name }).first()
  await row.hover()
  await expect(row.getByRole("button", { name: /Move .* to top level/ })).toHaveCount(0)
})
