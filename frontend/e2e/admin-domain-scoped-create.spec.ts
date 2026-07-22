/*
 * Praxis924 — C6 domain-scoped learning-path creation.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { test, expect } from "@playwright/test"
import { api, apiToken, findTechnologyBySlug, loginAsAdmin } from "./support/admin"

const TECH_SLUG = "ai-engineering"

let techId: string
let token: string
const createdDomains: string[] = []
const createdFrameworks: string[] = []

interface DomainOut { id: string; name: string }
interface FrameworkOut { id: string; name: string; domain_id: string | null }

test.beforeAll(async () => {
  token = await apiToken()
  techId = (await findTechnologyBySlug(token, TECH_SLUG)).id
})

test.afterAll(async () => {
  for (const id of createdFrameworks) {
    await api("DELETE", `/admin/frameworks/${id}`, token).catch(() => undefined)
  }
  for (const id of createdDomains.reverse()) {
    await api("DELETE", `/admin/domains/${id}`, token).catch(() => undefined)
  }
})

async function makeDomain(name: string): Promise<DomainOut> {
  const { data } = await api<DomainOut>(
    "POST", `/admin/technologies/${techId}/domains`, token, { name, kind: "specialization" },
  )
  createdDomains.push(data.id)
  return data
}

async function frameworksIn(domainId: string): Promise<FrameworkOut[]> {
  const { data } = await api<FrameworkOut[]>("GET", `/admin/domains/${domainId}/frameworks`, token)
  return data
}

test.beforeEach(async ({ page }) => {
  await loginAsAdmin(page)
})

test("the create form defaults to the technology's Core domain", async ({ page }) => {
  await page.goto(`/admin/technologies/${techId}`)
  const picker = page.getByTestId("domain-picker")
  await expect(picker).toBeVisible()

  // Core is the backend's default landing domain (get_or_create_default_domain).
  await expect(picker.locator("option:checked")).toContainText("Core")
})

test("creates the learning path in the picked domain, not in Core", async ({ page }) => {
  const target = await makeDomain(`C6 Target ${Date.now()}`)
  const pathName = `C6 Path ${Date.now()}`

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByTestId("domain-picker")).toBeVisible()

  // Select by value: labels are indented for the tree view, so an exact label
  // match is brittle and a RegExp is not accepted here.
  await page.locator("#create-path-domain").selectOption(target.id)
  await page.getByPlaceholder("e.g. Core C").fill(pathName)
  await page.getByRole("button", { name: /Create Learning Path/i }).click()

  await expect(page.getByText(pathName, { exact: true }).first()).toBeVisible({ timeout: 15_000 })

  const inTarget = await frameworksIn(target.id)
  const created = inTarget.find((f) => f.name === pathName)
  expect(created, "the path must land in the picked domain").toBeTruthy()
  if (created) createdFrameworks.push(created.id)
})

test("the tree's per-row add button preselects that row's domain", async ({ page }) => {
  const row = await makeDomain(`C6 RowPick ${Date.now()}`)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByRole("heading", { name: "Domains" })).toBeVisible()

  // Hover the row to reveal its actions, then use its "Add learning path".
  const domainRow = page.locator("[data-domain-row]").filter({ hasText: row.name }).first()
  await domainRow.hover()
  await domainRow.getByRole("button", { name: "Add learning path" }).click()

  await expect(page.locator("#create-path-domain")).toHaveValue(row.id)
})

test("still defaults sensibly when Core has been renamed", async ({ page }) => {
  // defaultDomainId() matches on slug, then kind, then falls back to the first
  // top-level domain. That fallback is business-critical: without it, renaming Core
  // would leave the create form with no destination and block authoring entirely.
  const { data: domains } = await api<Array<{ id: string; name: string; slug: string; parent_domain_id: string | null }>>(
    "GET", `/admin/technologies/${techId}/domains/all`, token,
  )
  const core = domains.find((d) => d.slug === "core" && !d.parent_domain_id)
  test.skip(!core, "no Core domain on this technology")

  const originalName = core!.name
  await api("PATCH", `/admin/domains/${core!.id}`, token, { name: "Renamed Core" })
  try {
    await page.goto(`/admin/technologies/${techId}`)
    const picker = page.locator("#create-path-domain")
    await expect(picker).toBeVisible()
    // Matched by slug, so the rename changes the label but not the default.
    await expect(picker).toHaveValue(core!.id)
  } finally {
    await api("PATCH", `/admin/domains/${core!.id}`, token, { name: originalName })
  }
})

test("a domain holding sub-domains is not selectable as a destination", async ({ page }) => {
  const parent = await makeDomain(`C6 Branch ${Date.now()}`)
  const { data: child } = await api<DomainOut>(
    "POST", `/admin/domains/${parent.id}/domains`, token, { name: `C6 Leaf ${Date.now()}` },
  )
  createdDomains.push(child.id)

  await page.goto(`/admin/technologies/${techId}`)
  await expect(page.getByTestId("domain-picker")).toBeVisible()

  // D9 again, this time in the picker: a branch cannot also hold learning paths,
  // so it must not be offered as a destination at all.
  const branchOption = page.locator("#create-path-domain option").filter({ hasText: parent.name })
  await expect(branchOption).toBeDisabled()
  await expect(page.locator("#create-path-domain option").filter({ hasText: child.name })).toBeEnabled()
})
