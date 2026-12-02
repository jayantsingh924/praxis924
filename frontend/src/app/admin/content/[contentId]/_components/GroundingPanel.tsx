/*
 * Praxis924 — admin: detailed grounding/pack metadata (Advanced / Details only).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The at-a-glance answer ("was this research-grounded, live vs draft?") lives in the header's
 * GroundingBadge (live) and the Workspace draft card (pending) — that's the ONE place each
 * question is answered, per the redesign's "no repeated information" rule. This panel is what's
 * left once that's factored out: the deep pack metadata (license, trust tier, source, degraded
 * warnings, run ids) an admin only wants after already knowing the headline, so it lives in
 * Advanced / Details, opened on demand rather than competing for attention on page load.
 */
"use client"

import { AlertTriangle } from "lucide-react"
import { LessonProvenance } from "../../../../../services/admin-service"

export function GroundingPanel({ prov }: { prov: LessonProvenance | null }) {
  if (!prov) return null

  const packs = prov.packs || []
  const researchPacks = packs.filter((p) => p.kind === "research")
  const headline = researchPacks[0] || packs[0] || null
  const degraded = researchPacks.some((p) => p.is_disabled || p.is_stale)

  // Nothing worth showing here if there's no pack at all and no run history yet.
  if (!headline && !prov.latest_generation_run_id && !prov.latest_research_run_id
    && Object.keys(prov.citations_by_method || {}).length === 0) {
    return null
  }

  return (
    <section className="rounded-lg border border-[#3a4a40]/20 bg-[#18221d] p-3">
      <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant mb-2">
        Grounding details
      </h3>

      {headline && (
        <>
          {headline.pinned_version && (
            <p className="text-sm text-on-surface">
              {headline.name?.replace(/^research:/, "").replace(/@.*$/, "").trim() || "pack"}{" "}
              <span className="text-on-surface-variant">@ {headline.pinned_version}</span>
            </p>
          )}
          <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-xs text-on-surface-variant">
            {headline.license && <span>licence {headline.license}</span>}
            {headline.trust_tier != null && <span>trust tier {headline.trust_tier}</span>}
            {headline.chunk_count != null && <span>pack holds {headline.chunk_count} chunks</span>}
            {headline.status && <span>pack {headline.status}</span>}
          </div>
          {headline.source_url && (
            <a
              href={headline.source_url}
              target="_blank"
              rel="noreferrer"
              className="mt-1.5 inline-block text-xs text-primary hover:underline break-all"
            >
              {headline.source_url}
            </a>
          )}
          {degraded && (
            // The genuinely confusing state: content WAS research-grounded, but a
            // regeneration now would ground differently. Saying so beats letting an admin
            // conclude the badge is wrong.
            <p className="mt-2 flex items-start gap-1.5 text-xs text-amber-300">
              <AlertTriangle className="w-3.5 h-3.5 mt-px shrink-0" />
              {researchPacks.some((p) => p.is_disabled)
                ? "This pack is now disabled — regenerating will NOT use it."
                : "This pack is marked stale — its pinned version has moved on."}
            </p>
          )}
        </>
      )}

      {Object.keys(prov.citations_by_method || {}).length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {Object.entries(prov.citations_by_method).map(([method, n]) => (
            <span
              key={method}
              className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded text-on-surface-variant bg-[#0f1714]"
            >
              {method} {n}
            </span>
          ))}
        </div>
      )}

      {(prov.latest_generation_run_id || prov.latest_research_run_id) && (
        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-on-surface-variant/70">
          {prov.latest_generation_run_id && (
            <span className="font-mono break-all">
              gen run {prov.latest_generation_run_id.slice(0, 8)}
              {prov.latest_generation_run_kind ? ` (${prov.latest_generation_run_kind})` : ""}
              {prov.latest_generation_run_status ? ` · ${prov.latest_generation_run_status}` : ""}
            </span>
          )}
          {prov.latest_research_run_id && (
            <span className="font-mono break-all">
              research run {prov.latest_research_run_id.slice(0, 8)}
              {prov.latest_research_run_status ? ` · ${prov.latest_research_run_status}` : ""}
            </span>
          )}
        </div>
      )}
    </section>
  )
}
