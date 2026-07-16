/*
 * Praxis924 — /sitemap.xml
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
import type { MetadataRoute } from "next"
import { absoluteUrl } from "../lib/site"

// Computed per request, never prerendered. This is load-bearing: the API is not
// reachable from the Docker build network, so a statically prerendered sitemap
// bakes in the fallback (static routes only, zero lessons) and serves that until
// the first revalidation. Crawlers fetch this a handful of times a day, so the
// per-request cost is irrelevant next to shipping an empty sitemap after a deploy.
export const dynamic = "force-dynamic"

// Still caps how stale the underlying catalogue data may be when fetch caching
// applies — lessons are published at unpredictable times.
export const revalidate = 3600

// Server-to-server base URL. NEXT_PUBLIC_API_URL is the *browser's* view of the
// API and is often "/api/v1" (relative, resolved by the nginx/Next rewrite) —
// useless from inside the container, where there's no origin to resolve against.
const INTERNAL_API = `${(process.env.BACKEND_INTERNAL_URL || "http://backend:8000").replace(/\/+$/, "")}/api/v1`

type Technology = { id: string; slug: string }
type Framework = { id: string }
type Lesson = { id: string; updated_at?: string | null }

/** Fetch JSON, or null on any failure. The sitemap must degrade to its static
 *  routes rather than 500: a sitemap that errors is worse than a partial one —
 *  Search Console drops the whole file, including the pages that were fine. */
async function fetchJson<T>(path: string): Promise<T | null> {
  try {
    const res = await fetch(`${INTERNAL_API}${path}`, {
      next: { revalidate },
      signal: AbortSignal.timeout(5000),
    })
    if (!res.ok) return null
    return (await res.json()) as T
  } catch {
    return null
  }
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const now = new Date()

  const staticRoutes: MetadataRoute.Sitemap = [
    { url: absoluteUrl("/"), lastModified: now, changeFrequency: "weekly", priority: 1 },
    { url: absoluteUrl("/learn"), lastModified: now, changeFrequency: "daily", priority: 0.9 },
    { url: absoluteUrl("/contact"), lastModified: now, changeFrequency: "yearly", priority: 0.6 },
    { url: absoluteUrl("/register"), lastModified: now, changeFrequency: "monthly", priority: 0.5 },
    { url: absoluteUrl("/login"), lastModified: now, changeFrequency: "yearly", priority: 0.3 },
    { url: absoluteUrl("/privacy"), lastModified: now, changeFrequency: "yearly", priority: 0.3 },
    { url: absoluteUrl("/terms"), lastModified: now, changeFrequency: "yearly", priority: 0.3 },
    { url: absoluteUrl("/security"), lastModified: now, changeFrequency: "yearly", priority: 0.3 },
  ]

  const technologies = await fetchJson<Technology[]>("/content/technologies")
  if (!technologies?.length) return staticRoutes

  const techRoutes: MetadataRoute.Sitemap = technologies.map((t) => ({
    url: absoluteUrl(`/learn/technologies/${t.slug}`),
    lastModified: now,
    changeFrequency: "weekly",
    priority: 0.8,
  }))

  // Fan out per technology, then per framework. The catalogue is small (tens of
  // rows) and this only runs once an hour, so the request count is a non-issue —
  // but it is why every leg is individually failure-tolerant.
  const frameworkGroups = await Promise.all(
    technologies.map((t) => fetchJson<Framework[]>(`/content/technologies/${t.slug}/frameworks`)),
  )
  const frameworks = frameworkGroups.flatMap((g) => g ?? [])

  const frameworkRoutes: MetadataRoute.Sitemap = frameworks.map((f) => ({
    url: absoluteUrl(`/learn/frameworks/${f.id}`),
    lastModified: now,
    changeFrequency: "weekly",
    priority: 0.7,
  }))

  const lessonGroups = await Promise.all(
    frameworks.map((f) => fetchJson<Lesson[]>(`/content/frameworks/${f.id}/items`)),
  )
  const lessonRoutes: MetadataRoute.Sitemap = lessonGroups.flatMap((g) => g ?? []).map((l) => ({
    url: absoluteUrl(`/learn/lessons/${l.id}`),
    lastModified: l.updated_at ? new Date(l.updated_at) : now,
    changeFrequency: "monthly",
    priority: 0.6,
  }))

  return [...staticRoutes, ...techRoutes, ...frameworkRoutes, ...lessonRoutes]
}
