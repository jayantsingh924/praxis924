/*
 * Praxis924 — /sitemap.xml
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { MetadataRoute } from "next"
import { absoluteUrl } from "@/shared/lib/site"
import { BLOG_POSTS } from "@/domains/marketing/blog"
import { readContent } from "@/domains/curriculum/api/content-server"

// Computed per request, never prerendered. This is load-bearing: the API is not
// reachable from the Docker build network, so a statically prerendered sitemap
// bakes in the fallback (static routes only, zero lessons) and serves that until
// the first revalidation. Crawlers fetch this a handful of times a day, so the
// per-request cost is irrelevant next to shipping an empty sitemap after a deploy.
export const dynamic = "force-dynamic"

// Still caps how stale the underlying catalogue data may be when fetch caching
// applies — lessons are published at unpredictable times.
export const revalidate = 3600

type Technology = { id: string; slug: string }
type DomainPathSummary = { id: string; slug: string }
type DomainNode = { slug: string; children: DomainNode[]; paths: DomainPathSummary[] }
type DomainTree = { domains: DomainNode[] }
type Lesson = { id: string; updated_at?: string | null }

/** JSON or null. The sitemap must degrade to its static routes rather than 500: a sitemap
 *  that errors is worse than a partial one — Search Console drops the whole file, including
 *  the pages that were fine. */
async function fetchJson<T>(path: string): Promise<T | null> {
  return (await readContent<T>(path, revalidate)).data
}

/** Walk a published-pruned domain tree (already server-projected) collecting each learning
 *  path's slug-path — the same shape the canonical Browse route (`/learn/[tech]/[...slugPath]`)
 *  and the Learner Projection resolve. Never re-derives grouping; only flattens what the server
 *  already grouped. */
function collectPaths(nodes: DomainNode[], prefix: string[]): { domainPath: string; pathSlug: string; pathId: string }[] {
  return nodes.flatMap((d) => {
    const here = [...prefix, d.slug]
    const own = d.paths.map((p) => ({ domainPath: here.join("/"), pathSlug: p.slug, pathId: p.id }))
    return [...own, ...collectPaths(d.children, here)]
  })
}

// `lastModified` appears only where a real date exists. Stamping every page "now" teaches
// crawlers to ignore the field, including on lessons, where it is true.
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const staticRoutes: MetadataRoute.Sitemap = [
    { url: absoluteUrl("/"), changeFrequency: "weekly", priority: 1 },
    { url: absoluteUrl("/learn"), changeFrequency: "daily", priority: 0.9 },
    { url: absoluteUrl("/blog"), lastModified: new Date(BLOG_POSTS[0].date), changeFrequency: "weekly", priority: 0.7 },
    ...BLOG_POSTS.map((p) => ({
      url: absoluteUrl(`/blog/${p.slug}`),
      lastModified: new Date(p.date),
      changeFrequency: "yearly" as const,
      priority: 0.6,
    })),
    { url: absoluteUrl("/about"), changeFrequency: "monthly", priority: 0.6 },
    { url: absoluteUrl("/contact"), changeFrequency: "yearly", priority: 0.6 },
    { url: absoluteUrl("/register"), changeFrequency: "monthly", priority: 0.5 },
    { url: absoluteUrl("/login"), changeFrequency: "yearly", priority: 0.3 },
    { url: absoluteUrl("/privacy"), changeFrequency: "yearly", priority: 0.3 },
    { url: absoluteUrl("/terms"), changeFrequency: "yearly", priority: 0.3 },
    { url: absoluteUrl("/security"), changeFrequency: "yearly", priority: 0.3 },
  ]

  const technologies = await fetchJson<Technology[]>("/technologies")
  if (!technologies?.length) return staticRoutes

  const techRoutes: MetadataRoute.Sitemap = technologies.map((t) => ({
    url: absoluteUrl(`/learn/${t.slug}`),
    changeFrequency: "weekly",
    priority: 0.8,
  }))

  // Fan out per technology, walking the same published-pruned domain tree the Browse route
  // renders (Learner Projection) — no re-derived grouping, and dead paths with zero published
  // lessons are already excluded. The catalogue is small (tens of rows) and this only runs once
  // an hour, so the request count is a non-issue — but it is why every leg is failure-tolerant.
  const treeByTech = await Promise.all(
    technologies.map((t) => fetchJson<DomainTree>(`/technologies/${t.slug}/domains`)),
  )
  const pathsByTech = technologies.map((t, i) => ({
    tech: t,
    paths: collectPaths(treeByTech[i]?.domains ?? [], []),
  }))

  const frameworkRoutes: MetadataRoute.Sitemap = pathsByTech.flatMap(({ tech, paths }) =>
    paths.map((p) => ({
      url: absoluteUrl(`/learn/${tech.slug}/${p.domainPath}/${p.pathSlug}`),
      changeFrequency: "weekly" as const,
      priority: 0.7,
    })),
  )

  const allPaths = pathsByTech.flatMap(({ paths }) => paths)
  const lessonGroups = await Promise.all(
    allPaths.map((p) => fetchJson<Lesson[]>(`/frameworks/${p.pathId}/items`)),
  )
  const lessonRoutes: MetadataRoute.Sitemap = lessonGroups.flatMap((g) => g ?? []).map((l) => ({
    url: absoluteUrl(`/learn/lessons/${l.id}`),
    lastModified: l.updated_at ? new Date(l.updated_at) : undefined,
    changeFrequency: "monthly",
    priority: 0.6,
  }))

  return [...staticRoutes, ...techRoutes, ...frameworkRoutes, ...lessonRoutes]
}
