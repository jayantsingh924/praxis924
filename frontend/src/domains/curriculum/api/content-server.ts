/*
 * Praxis924 — server-side reads of the public content API (sitemap, learn pages).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Import from server files only. Every read is anonymous: the learner's token lives in
 * localStorage, so the server never has it. That is also what makes the shared cache safe —
 * nothing personal can enter it, and a paywalled lesson simply comes back as `data: null`.
 */
import { cache } from "react"
import type { Technology } from "../types"
import type { LearnerLesson, LessonContext, ProjDomain, ProjDomainTree, ProjPath } from "./content-service"

// NEXT_PUBLIC_API_URL is the *browser's* view of the API and is usually relative ("/api/v1"),
// which has no origin to resolve against inside the container.
const INTERNAL_API = `${(process.env.BACKEND_INTERNAL_URL || "http://backend:8000").replace(/\/+$/, "")}/api/v1/content`

/** How long the first paint may lag a publish. The browser re-reads live data right after. */
const REVALIDATE_SECONDS = 300

export type ServerRead<T> = {
  data: T | null
  /** The API answered and says this does not exist. False for an outage, which must never
   *  become a 404: search engines drop pages that return one. */
  missing: boolean
}

export async function readContent<T>(path: string, revalidate = REVALIDATE_SECONDS): Promise<ServerRead<T>> {
  try {
    const res = await fetch(`${INTERNAL_API}${path}`, {
      next: { revalidate },
      signal: AbortSignal.timeout(5000),
    })
    if (res.ok) return { data: (await res.json()) as T, missing: false }
    // 422 = the id is not even a UUID.
    return { data: null, missing: res.status === 404 || res.status === 422 }
  } catch {
    return { data: null, missing: false }
  }
}

// cache(): generateMetadata and the page both ask, one request serves both.
export const readTechnologies = cache(() => readContent<Technology[]>("/technologies"))
export const readLesson = cache((id: string) => readContent<LearnerLesson>(`/items/${encodeURIComponent(id)}`))
export const readLessonContext = cache((id: string) =>
  readContent<LessonContext>(`/lessons/${encodeURIComponent(id)}/context`),
)

export type BrowseView =
  | { kind: "tree"; data: ProjDomainTree }
  | { kind: "domain"; data: ProjDomain }
  | { kind: "path"; data: ProjPath }

/** The same resolution order the browse page uses in the browser: a longer slug-path is a
 *  specialization first, and only then a learning path under one. */
export const readBrowse = cache(async (techSlug: string, joined: string): Promise<ServerRead<BrowseView>> => {
  const tech = encodeURIComponent(techSlug)
  if (!joined) {
    const { data, missing } = await readContent<ProjDomainTree>(`/technologies/${tech}/domains`)
    return { data: data && { kind: "tree", data }, missing }
  }
  const domain = await readContent<ProjDomain>(`/domains/${tech}/${joined}`)
  if (domain.data) return { data: { kind: "domain", data: domain.data }, missing: false }
  if (!domain.missing) return { data: null, missing: false }
  const { data, missing } = await readContent<ProjPath>(`/paths/${tech}/${joined}`)
  return { data: data && { kind: "path", data }, missing }
})
