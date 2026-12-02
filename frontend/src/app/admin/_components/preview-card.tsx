/*
 * Praxis924 — admin: shared "N rows + View all" preview card
 * (admin-analytics-dashboard-redesign, P1.2).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * One shell used four ways in the Recent Activity section, rather than four
 * near-identical card components that would drift out of sync visually over
 * time — the card only owns chrome (icon, title, "View all" link, empty
 * state); callers pass their own row rendering as children.
 */
"use client"

import Link from "next/link"

export function PreviewCard({
  title,
  icon,
  viewAllHref,
  isEmpty,
  emptyLabel,
  children,
}: {
  title: string
  icon: React.ReactNode
  /** Omit when the preview already shows the complete list (e.g. a top-5 that
   * has no "full" version beyond itself) — no dead "View all" link then. */
  viewAllHref?: string
  isEmpty: boolean
  emptyLabel: string
  children: React.ReactNode
}) {
  return (
    <div className="min-w-0 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex items-center justify-between mb-4 gap-3">
        <h3 className="flex items-center gap-2 text-sm font-bold text-on-surface">
          <span className="text-primary">{icon}</span> {title}
        </h3>
        {viewAllHref && (
          <Link href={viewAllHref} className="text-xs text-primary hover:underline shrink-0">
            View all →
          </Link>
        )}
      </div>
      {isEmpty ? (
        <p className="text-sm text-on-surface-variant py-6 text-center">{emptyLabel}</p>
      ) : (
        children
      )}
    </div>
  )
}

export default PreviewCard
