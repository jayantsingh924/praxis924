/*
 * Praxis924 — self-provisioning e2e catalogue fixtures.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS EXISTS: the specs used to assume a hand-made technology ("ai-engineering")
 * and a hand-made domain tree existed in the dev database. Two things went wrong.
 *
 *   1. The V2 content reset deleted that data and every spec broke at once — a
 *      regression suite that depends on hand-curated content is not a safety net,
 *      it is a second thing to maintain.
 *   2. Per-spec cleanup was unreliable: `afterAll` deleted domains it had created,
 *      but the server refuses to delete a domain that has since gained a child or a
 *      learning path, so failures accumulated silently. 280 orphan domains and 68
 *      orphan frameworks had built up in dev before anyone looked.
 *
 * So a run now creates its OWN technology and tears the whole thing down by deleting
 * that one technology — `domains.technology_id` and `frameworks.domain_id` cascade,
 * which makes cleanup a single call that cannot half-succeed.
 */
import { api } from "./admin"

export interface CatalogueFixture {
  technology: { id: string; name: string; slug: string }
  /** Leaf domain holding learning paths — exercises the D9 "cannot add sub-domain" rule. */
  core: { id: string; name: string }
  /** Branch domain holding sub-domains — exercises "cannot add learning path". */
  branch: { id: string; name: string }
  child: { id: string; name: string }
  /** Depth 2, to prove nesting renders. */
  grandchild: { id: string; name: string }
  /** Empty domain — a valid drop target that must stay visible. */
  empty: { id: string; name: string }
  paths: Array<{ id: string; name: string }>
}

interface Row { id: string; name: string; slug: string }

/**
 * Build an isolated catalogue for one spec file.
 *
 * `tag` must be unique per spec file so parallel-safe naming holds even though the
 * suite currently runs with a single worker.
 */
export async function createCatalogue(token: string, tag: string): Promise<CatalogueFixture> {
  const stamp = `${tag}-${Math.floor(Date.now() / 1000)}`

  const { data: technology, status } = await api<Row>("POST", "/admin/technologies", token, {
    name: `E2E ${stamp}`,
    slug: `e2e-${stamp}`.toLowerCase(),
  })
  if (status !== 201) throw new Error(`fixture technology failed: ${status}`)

  const domain = async (name: string, parentId?: string) => {
    const path = parentId
      ? `/admin/domains/${parentId}/domains`
      : `/admin/technologies/${technology.id}/domains`
    const { data, status: st } = await api<Row>("POST", path, token, {
      name, kind: parentId ? "framework" : "specialization",
    })
    if (st !== 201) throw new Error(`fixture domain '${name}' failed: ${st}`)
    return data
  }

  // Mirrors the shape the specs assert against: a populated leaf, a branch nested
  // two deep, and an empty domain.
  const core = await domain("Core")
  const branch = await domain("Web Development")
  const child = await domain("APIs & Serving", branch.id)
  const grandchild = await domain("Streaming", child.id)
  const empty = await domain("Evaluation")

  const paths: Array<{ id: string; name: string }> = []
  for (const name of ["LLM Foundations", "Prompt Engineering"]) {
    const { data } = await api<Row>("POST", `/admin/domains/${core.id}/frameworks`, token, { name })
    paths.push(data)
  }

  return { technology, core, branch, child, grandchild, empty, paths }
}

/**
 * Tear down everything the fixture created.
 *
 * One delete, because the technology cascades to domains and frameworks. This is
 * why the fixture owns its own technology rather than borrowing a shared one: there
 * is no partial-cleanup state to leak.
 */
export async function destroyCatalogue(token: string, fixture: CatalogueFixture | null) {
  if (!fixture) return
  await api("DELETE", `/admin/technologies/${fixture.technology.id}`, token).catch(() => undefined)
}

/** Remove catalogue rows any earlier crashed run left behind. */
export async function sweepStaleFixtures(token: string) {
  const { data } = await api<Row[]>("GET", "/admin/technologies", token)
  const stale = (data ?? []).filter((t) => t.slug?.startsWith("e2e-"))
  for (const t of stale) {
    await api("DELETE", `/admin/technologies/${t.id}`, token).catch(() => undefined)
  }
  return stale.length
}
