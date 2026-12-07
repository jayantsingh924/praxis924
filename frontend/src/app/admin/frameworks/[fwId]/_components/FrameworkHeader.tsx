/*
 * Praxis924 — admin: framework page header (breadcrumb, title, stat strip, actions).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import Link from "next/link"

import { SlidersHorizontal, Database } from "lucide-react"
import { ContentSummary, Domain, Framework } from "@/domains/curriculum/types"
import { DomainBreadcrumb } from "@/domains/curriculum/components/admin/DomainBreadcrumb"

export interface LessonStats {
  total: number
  generated: number
  published: number
  pending: number
  failed: number
}

export function computeStats(items: ContentSummary[]): LessonStats {
  return {
    total: items.length,
    generated: items.filter((i) => i.generation_status === "generated").length,
    published: items.filter((i) => i.status === "published").length,
    pending: items.filter((i) => i.generation_status === "pending").length,
    failed: items.filter((i) => i.generation_status === "failed").length,
  }
}

export function FrameworkHeader({
  framework,
  domains,
  stats,
  dataSourceCount,
  groundingHref,
}: {
  framework: Framework | null
  /** All domains of this framework's technology, for the breadcrumb trail. */
  domains: Domain[]
  stats: LessonStats
  dataSourceCount: number
  /** Link to the dedicated Grounding & authoring page (was a drawer trigger). */
  groundingHref: string
}) {
  return (
    <div className="space-y-5">
      {/* Was a hardcoded "Technologies / Learning Paths / <name>" whose middle link
          interpolated framework.technology_id — a field the contract migration made
          derived and most routes left null, so it rendered
          /admin/technologies/undefined. The trail now walks the real Domain
          hierarchy and links only to ids that exist. */}
      <DomainBreadcrumb
        technology={
          framework?.technology_id && framework.technology_name
            ? { id: framework.technology_id, name: framework.technology_name }
            : null
        }
        domains={domains}
        domainId={framework?.domain_id}
        current={framework?.name}
      />

      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">{framework?.name} — Lessons</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Manage this learning path&apos;s lessons. Open <strong>Setup</strong> to design a syllabus, add data
            sources, or create a lesson manually.
          </p>
        </div>
        <Link
          href={groundingHref}
          data-testid="open-grounding"
          className="h-10 px-4 inline-flex items-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all shrink-0"
        >
          <SlidersHorizontal className="w-4 h-4" /> AI sources
        </Link>
      </div>

      {/* Stat strip */}
      {stats.total > 0 && (
        <div className="flex items-center gap-x-4 gap-y-1.5 flex-wrap text-sm">
          <Stat label="lessons" value={stats.total} tone="text-on-surface" />
          <Dot />
          <Stat label="generated" value={stats.generated} tone="text-emerald-300" />
          <Dot />
          <Stat label="published" value={stats.published} tone="text-emerald-300" />
          <Dot />
          <Stat label="pending" value={stats.pending} tone="text-slate-300" />
          {stats.failed > 0 && (
            <>
              <Dot />
              <Stat label="failed" value={stats.failed} tone="text-red-300" />
            </>
          )}
          <Dot />
          <span className="inline-flex items-center gap-1 text-on-surface-variant">
            <Database className="w-3.5 h-3.5" />
            {dataSourceCount} source{dataSourceCount === 1 ? "" : "s"}
          </span>
        </div>
      )}
    </div>
  )
}

function Stat({ label, value, tone }: { label: string; value: number; tone: string }) {
  return (
    <span className="inline-flex items-baseline gap-1">
      <span className={`font-bold ${tone}`}>{value}</span>
      <span className="text-on-surface-variant">{label}</span>
    </span>
  )
}

const Dot = () => <span className="text-on-surface-variant/40">·</span>
