/*
 * Praxis924 — C5 domain breadcrumbs, real-browser verification.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import { test, expect } from "@playwright/test"
import { api, apiToken, findTechnologyBySlug, loginAsAdmin } from "./support/admin"

const TECH_SLUG = "ai-engineering"

let techId: string
let techName: string
let token: string
const createdDomains: string[] = []
const createdFrameworks: string[] = []

interface DomainOut { id: string; name: string; parent_domain_id: string | null }
interface FrameworkOut { id: string; name: string; domain_id: string | null }

test.beforeAll(async () => {
  token = await apiToken()
  const tech = await findTechnologyBySlug(token, TECH_SLUG)
  techId = tech.id
  techName = tech.name
})

test.afterAll(async () => {
  for (const id of createdFrameworks) {
    await api("DELETE", `/admin/frameworks/${id}`, token).catch(() => undefined)
  }
  for (const id of createdDomains.reverse()) {
    await api("DELETE", `/admin/domains/${id}`, token).catch(() => undefined)
  }
})

async function makeDomain(name: string, parentId?: string): Promise<DomainOut> {
  const path = parentId
    ? `/admin/domains/${parentId}/domains`
    : `/admin/technologies/${techId}/domains`
  const { data } = await api<DomainOut>("POST", path, token, { name, kind: "specialization" })
  createdDomains.push(data.id)
  return data
}

async function makeFramework(domainId: string, name: string): Promise<FrameworkOut> {
  const { data } = await api<FrameworkOut>("POST", `/admin/domains/${domainId}/frameworks`, token, { name })
  createdFrameworks.push(data.id)
  return data
}

const crumb = (page: import("@playwright/test").Page) => page.getByTestId("domain-breadcrumb")

test.beforeEach(async ({ page }) => {
  await loginAsAdmin(page)
})

test("resolves Technology / Domain / Framework", async ({ page }) => {
  const stamp = Date.now()
  const domain = await makeDomain(`BC Domain ${stamp}`)
  const fw = await makeFramework(domain.id, `BC Path ${stamp}`)

  await page.goto(`/admin/frameworks/${fw.id}`)

  const trail = crumb(page)
  await expect(trail).toBeVisible()
  await expect(trail).toContainText(techName)
  await expect(trail).toContainText(domain.name)
  await expect(trail).toContainText(fw.name)
})

test("resolves an arbitrarily deep domain chain", async ({ page }) => {
  const stamp = Date.now()
  const l1 = await makeDomain(`BC L1 ${stamp}`)
  const l2 = await makeDomain(`BC L2 ${stamp}`, l1.id)
  const l3 = await makeDomain(`BC L3 ${stamp}`, l2.id)
  const l4 = await makeDomain(`BC L4 ${stamp}`, l3.id)
  const fw = await makeFramework(l4.id, `BC Deep Path ${stamp}`)

  await page.goto(`/admin/frameworks/${fw.id}`)

  const trail = crumb(page)
  await expect(trail).toBeVisible()
  // The nearest ancestors are always shown; deeper chains truncate in the middle,
  // so the ROOT of the chain may be behind the ellipsis — the immediate parents
  // are what orient you.
  await expect(trail).toContainText(l4.name)
  await expect(trail).toContainText(l3.name)
  await expect(trail).toContainText(fw.name)
  await expect(trail).toContainText(techName)
})

test("never links to an undefined technology", async ({ page }) => {
  const stamp = Date.now()
  const domain = await makeDomain(`BC Link ${stamp}`)
  const fw = await makeFramework(domain.id, `BC Link Path ${stamp}`)

  await page.goto(`/admin/frameworks/${fw.id}`)
  // The trail renders its root link first and fills in Technology / Domain once
  // the framework and domain list arrive, so wait for a populated segment before
  // reading hrefs — otherwise this samples an empty breadcrumb and passes for the
  // wrong reason.
  await expect(crumb(page)).toContainText(fw.name)

  // The regression this commit exists for: framework.technology_id became a
  // derived field that most routes left null, and the old trail interpolated it
  // straight into an href.
  const hrefs = await crumb(page).locator('a[href*="/admin/technologies/"]').evaluateAll((els) =>
    els.map((e) => e.getAttribute("href") ?? ""),
  )
  expect(hrefs.length).toBeGreaterThan(0)
  for (const href of hrefs) {
    expect(href, `broken breadcrumb link: ${href}`).not.toContain("undefined")
    expect(href).not.toContain("null")
  }
})

test("follows the framework after it is re-parented", async ({ page }) => {
  const stamp = Date.now()
  const from = await makeDomain(`BC From ${stamp}`)
  const to = await makeDomain(`BC To ${stamp}`)
  const fw = await makeFramework(from.id, `BC Moving Path ${stamp}`)

  await page.goto(`/admin/frameworks/${fw.id}`)
  await expect(crumb(page)).toContainText(from.name)

  // Move it the way C4's drag does, then reload: the trail is derived, not cached,
  // so it must now read through the new parent.
  await api("POST", `/admin/frameworks/${fw.id}/move`, token, { new_domain_id: to.id })

  await page.reload()
  const trail = crumb(page)
  await expect(trail).toContainText(to.name)
  await expect(trail).not.toContainText(from.name)
})

test("follows a domain that is itself re-parented", async ({ page }) => {
  const stamp = Date.now()
  const root = await makeDomain(`BC Root ${stamp}`)
  const mover = await makeDomain(`BC Mover ${stamp}`)
  const fw = await makeFramework(mover.id, `BC Nested Path ${stamp}`)

  await page.goto(`/admin/frameworks/${fw.id}`)
  await expect(crumb(page)).toContainText(mover.name)

  // Nest `mover` under `root` — the trail should gain a level without any change
  // to the framework itself.
  await api("POST", `/admin/domains/${mover.id}/move`, token, { new_parent_domain_id: root.id })

  await page.reload()
  const trail = crumb(page)
  await expect(trail).toContainText(root.name)
  await expect(trail).toContainText(mover.name)
})
