/*
 * Praxis924 — legacy route: /learn/frameworks/[fwId] → the canonical Browse slug-path.
 * The flat lesson timeline this page rendered (hardcoded LEVEL_ORDER buckets, its own fetch of
 * `/frameworks/{id}/items`, Domain tier skipped) is RETIRED by the Learner Projection
 * (surface 4, inventory item B4). Kept only as a redirect so the sitemap and old bookmarks
 * still resolve — the server resolves fwId → {tech, domain path, path slug}; the client renders
 * nothing but the redirect.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import { Loader2 } from "lucide-react"
import { contentService } from "@/domains/curriculum/api/content-service"

export default function LegacyFrameworkRedirect() {
  const router = useRouter()
  const params = useParams()
  const fwId = params.fwId as string
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    let cancelled = false
    contentService
      .resolveFramework(fwId)
      .then((r) => {
        if (cancelled) return
        router.replace(`/learn/${r.tech_slug}/${r.domain_path}/${r.path_slug}`)
      })
      .catch(() => { if (!cancelled) setNotFound(true) })
    return () => { cancelled = true }
  }, [fwId, router])

  if (notFound)
    return <div className="max-w-3xl mx-auto py-16 text-center text-on-surface-variant">Not found — this content may not be published yet.</div>
  return (
    <div className="flex justify-center py-20">
      <Loader2 className="w-6 h-6 animate-spin text-primary" />
    </div>
  )
}
