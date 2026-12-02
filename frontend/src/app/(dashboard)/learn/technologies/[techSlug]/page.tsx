/*
 * Praxis924 — legacy route: /learn/technologies/[techSlug] → /learn/[techSlug].
 * The flat framework listing this page rendered (hardcoded learning_level buckets, Domain tier
 * skipped) is RETIRED by the Learner Projection (surface 4). Kept only as a redirect so old
 * links keep working.  Copyright (c) 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { use, useEffect } from "react"
import { useRouter } from "next/navigation"

export default function LegacyTechnologyRedirect({
  params,
}: {
  params: Promise<{ techSlug: string }>
}) {
  const { techSlug } = use(params)
  const router = useRouter()
  useEffect(() => {
    router.replace(`/learn/${techSlug}`)
  }, [router, techSlug])
  return null
}
