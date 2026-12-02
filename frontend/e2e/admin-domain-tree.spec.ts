/*
 * Praxis924 — C3 admin domain tree, real-browser verification.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Covers what `next build` cannot: that the tree actually renders, that expansion
 * survives a reload via localStorage, and that the D9 branch-XOR-leaf rule is visible
 * as disabled buttons rather than discovered through a 422.
 */
import { test, expect, type Page } from "@playwright/test"
import { apiToken, loginAsAdmin } from "./support/admin"
import { createCatalogue, destroyCatalogue, sweepStaleFixtures, type CatalogueFixture } from "./support/fixtures"

// The tree shape under test. Provisioned per run rather than assumed to exist:
// a populated leaf, a branch nested two deep, and an empty domain.
const CORE = "Core"
const BRANCH = "Web Development"
const CHILD = "APIs & Serving"
const GRANDCHILD = "Streaming"
const EMPTY = "Evaluation"

let techId: string
let token: string
let fixture: CatalogueFixture | null = null

test.beforeAll(async () => {
  token = await apiToken()
  await sweepStaleFixtures(token)
  fixture = await createCatalogue(token, "tree")
  techId = fixture.technology.id
})

test.afterAll(async () => {
  await destroyCatalogue(token, fixture)
})

/**
 * A domain row, scoped to the tree.
 *
 * Never match a domain by bare text: the create form's domain picker renders the
 * same names as `<option>` elements, which are hidden, so a loose locator
 * silently resolves to the wrong node — that is exactly how these specs broke
 * when C6 added the picker.
 */
const row = (page: Page, name: string) =>
  page.locator("[data-domain-row]").filter({ hasText: name }).first()

async function openTechnology(page: Page) {
  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()
}

test.beforeEach(async ({ page }) => {
  await loginAsAdmin(page)
  // Start from a known expansion state so persistence assertions are meaningful.
  await page.evaluate((id) => window.localStorage.removeItem(`admin.domainTree.expanded.${id}`), techId)
})

test("renders the domain tree with top-level domains expanded by default", async ({ page }) => {
  await openTechnology(page)

  for (const name of [CORE, BRANCH, EMPTY]) {
    await expect(row(page, name)).toBeVisible()
  }
  // Nothing stored => top level opens, so a direct child is already visible.
  await expect(row(page, CHILD)).toBeVisible()
})

test("nested domains render, and collapsing hides descendants", async ({ page }) => {
  await openTechnology(page)

  // Expand the middle node to reach depth 2.
  await page.getByRole("button", { name: `Expand ${CHILD}` }).click()
  await expect(row(page, GRANDCHILD)).toBeVisible()

  // Collapsing the top of that subtree hides everything under it.
  await page.getByRole("button", { name: `Collapse ${BRANCH}` }).click()
  await expect(page.locator("[data-domain-row]").filter({ hasText: CHILD })).toHaveCount(0)
  await expect(page.locator("[data-domain-row]").filter({ hasText: GRANDCHILD })).toHaveCount(0)
})

test("empty domains stay visible and can be opened to show their empty state", async ({ page }) => {
  await openTechnology(page)

  // Visible even though it holds nothing — it is a real node, and a C4 drop target.
  await expect(row(page, EMPTY)).toBeVisible()

  // Top level starts expanded, so collapse then re-open to prove the expander works
  // on a domain with no children at all. This is the case that regressed: the
  // expander was disabled, making the empty state unreachable.
  await page.getByRole("button", { name: `Collapse ${EMPTY}` }).click()
  await page.getByRole("button", { name: `Expand ${EMPTY}` }).click()
  await expect(page.getByText("No learning paths yet").first()).toBeVisible()
})

test("expansion state survives a reload", async ({ page }) => {
  await openTechnology(page)

  await page.getByRole("button", { name: `Expand ${CHILD}` }).click()
  await expect(row(page, GRANDCHILD)).toBeVisible()

  const stored = await page.evaluate(
    (id) => window.localStorage.getItem(`admin.domainTree.expanded.${id}`), techId,
  )
  expect(stored, "expansion should be persisted per technology").toBeTruthy()

  await page.reload()
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()
  // The deep node is visible again without re-expanding anything.
  await expect(row(page, GRANDCHILD)).toBeVisible()
})

test("collapse all / expand all drive the whole tree", async ({ page }) => {
  await openTechnology(page)

  await page.getByRole("button", { name: /Collapse all/i }).click()
  await expect(page.locator("[data-domain-row]").filter({ hasText: CHILD })).toHaveCount(0)

  await page.getByRole("button", { name: /Expand all/i }).click()
  await expect(row(page, GRANDCHILD)).toBeVisible()
})

test("D9 is enforced in the UI: a leaf cannot take sub-domains", async ({ page }) => {
  await openTechnology(page)

  await row(page, CORE).hover()
  const addSub = page
    .locator(`button[title*="cannot also hold sub-domains"]`)
    .first()
  await expect(addSub, "Core holds learning paths, so Add sub-domain must be disabled")
    .toBeDisabled()
})

test("D9 is enforced in the UI: a branch cannot take learning paths", async ({ page }) => {
  await openTechnology(page)

  await row(page, BRANCH).hover()
  const addPath = page
    .locator(`button[title*="cannot also hold learning paths"]`)
    .first()
  await expect(addPath, "Web Development holds sub-domains, so Add learning path must be disabled")
    .toBeDisabled()
})

test("the page does not scroll horizontally", async ({ page }) => {
  await openTechnology(page)
  // Applies at both project widths; the 375px run is the one that matters.
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow, "body must never scroll horizontally").toBeLessThanOrEqual(0)
})
