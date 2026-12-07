/*
 * Praxis924 — loads the domain list a breadcrumb trail is derived from.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { adminService } from "../api/admin-service"
import { type Domain } from "../types"

/**
 * Every domain of a technology, for `DomainBreadcrumb` to walk.
 *
 * One request per technology regardless of tree depth — the ancestor chain is
 * derived client-side from the flat list rather than fetched level by level.
 * Reloads when the technology changes, which is also what makes a trail correct
 * again after a drag re-parents something: the list is refetched and the path
 * falls out of it.
 *
 * Failures are swallowed to an empty list on purpose. A breadcrumb is navigation
 * chrome; if it cannot be built the page must still render its actual content
 * rather than surface an error for a decoration.
 */
export function useDomainTrail(technologyId: string | null | undefined) {
  const [domains, setDomains] = useState<Domain[]>([])

  useEffect(() => {
    if (!technologyId) {
      setDomains([])
      return
    }
    let cancelled = false
    adminService
      .listAllDomains(technologyId)
      .then((rows) => {
        if (!cancelled) setDomains(rows)
      })
      .catch(() => {
        if (!cancelled) setDomains([])
      })
    return () => {
      cancelled = true
    }
  }, [technologyId])

  return domains
}
