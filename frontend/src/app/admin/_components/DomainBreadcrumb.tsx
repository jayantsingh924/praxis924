/*
 * Praxis924 — admin breadcrumb across the V2 Domain hierarchy.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import Link from "next/link"
import { ArrowLeft } from "lucide-react"
import { domainPath, type Domain } from "../../../services/admin-service"

/** How many ancestors to show before collapsing the middle into an ellipsis. */
const MAX_VISIBLE_ANCESTORS = 3

export interface DomainBreadcrumbProps {
  /** Technology the trail is rooted at. Null while still loading. */
  technology: { id: string; name: string } | null
  /** Every domain of that technology — the ancestor chain is derived from it. */
  domains: Domain[]
  /** The domain the current item sits in. */
  domainId: string | null | undefined
  /** Trailing, non-linked label: the framework or lesson being viewed. */
  current?: string
}

/**
 * Technology / Domain / … / Framework.
 *
 * The ancestor chain is computed from the technology's full domain list rather
 * than requested per level, so an arbitrarily deep tree costs no extra round
 * trips and the trail re-derives itself for free after a drag re-parents a
 * domain — the list is reloaded, and the path falls out of it.
 *
 * Every segment is rendered from data that is actually present. The previous
 * breadcrumb interpolated `framework.technology_id`, which the contract migration
 * had turned into a derived field that most routes left null, so the link read
 * `/admin/technologies/undefined`. Nothing here links to an id it does not have.
 */
export function DomainBreadcrumb({ technology, domains, domainId, current }: DomainBreadcrumbProps) {
  const trail = domainId ? domainPath(domains, domainId) : []

  // Deep trees truncate in the middle: the root and the immediate parents carry
  // the orientation, and the intermediate levels are the least useful to show.
  const truncated = trail.length > MAX_VISIBLE_ANCESTORS
  const shown = truncated ? trail.slice(trail.length - MAX_VISIBLE_ANCESTORS) : trail

  return (
    <nav
      aria-label="Breadcrumb"
      data-testid="domain-breadcrumb"
      className="flex items-center gap-2 text-sm text-on-surface-variant flex-wrap"
    >
      <Link href="/admin" className="inline-flex items-center gap-1 hover:text-on-surface">
        <ArrowLeft className="w-4 h-4" /> Technologies
      </Link>

      {technology && (
        <>
          <span aria-hidden>/</span>
          <Link href={`/admin/technologies/${technology.id}`} className="hover:text-on-surface">
            {technology.name}
          </Link>
        </>
      )}

      {truncated && (
        <>
          <span aria-hidden>/</span>
          <span title={trail.map((d) => d.name).join(" / ")}>…</span>
        </>
      )}

      {shown.map((domain) => (
        <span key={domain.id} className="inline-flex items-center gap-2">
          <span aria-hidden>/</span>
          {/* Domains have no page of their own yet; they anchor into the tree,
              which is where an admin can actually act on them. */}
          <Link
            href={`/admin/technologies/${domain.technology_id}#domain-${domain.id}`}
            className="hover:text-on-surface"
          >
            {domain.name}
          </Link>
        </span>
      ))}

      {current && (
        <>
          <span aria-hidden>/</span>
          <span className="text-on-surface" aria-current="page">{current}</span>
        </>
      )}
    </nav>
  )
}
