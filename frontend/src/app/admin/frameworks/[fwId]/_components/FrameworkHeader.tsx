/*
 * Praxis924 — admin: framework page header (breadcrumb, title, stat strip, actions).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import Link from "next/link"
import { ArrowLeft, SlidersHorizontal, Database } from "lucide-react"
import { ContentSummary, Framework } from "../../../../../services/admin-service"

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
  stats,
  dataSourceCount,
  onOpenSetup,
}: {
  framework: Framework | null
  stats: LessonStats
  dataSourceCount: number
  onOpenSetup: () => void
}) {
  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2 text-sm text-on-surface-variant flex-wrap">
        <Link href="/admin" className="inline-flex items-center gap-1 hover:text-on-surface">
          <ArrowLeft className="w-4 h-4" /> Technologies
        </Link>
        {framework && (
          <>
            <span>/</span>
            <Link href={`/admin/technologies/${framework.technology_id}`} className="hover:text-on-surface">
              Learning Paths
            </Link>
            <span>/</span>
            <span className="text-on-surface">{framework.name}</span>
          </>
        )}
      </div>

      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">{framework?.name} — Lessons</h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Manage this learning path&apos;s lessons. Open <strong>Setup</strong> to design a syllabus, add data
            sources, or create a lesson manually.
          </p>
        </div>
        <button
          onClick={onOpenSetup}
          className="h-10 px-4 inline-flex items-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all shrink-0"
        >
          <SlidersHorizontal className="w-4 h-4" /> Setup &amp; sources
        </button>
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
