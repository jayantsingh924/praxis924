/*
 * Praxis924 — admin: lesson grounding provenance (was a research pack used, and which one).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { BrainCircuit, FileText, AlertTriangle } from "lucide-react"
import { LessonProvenance } from "../../../../../services/admin-service"

/**
 * Answers one question an admin previously had to guess at: was this lesson's content
 * actually grounded in a research pack? "Regenerate produced a new draft" looks identical
 * either way, so the only signal used to be the prose itself.
 *
 * Everything here comes from stored rows (citations -> packs -> runs) via
 * /admin/content/{id}/provenance. Nothing is inferred from the lesson text.
 */
export function GroundingPanel({ prov }: { prov: LessonProvenance | null }) {
  if (!prov) return null

  const research = prov.mode === "research"
  const packs = prov.packs || []
  // Only the packs this lesson's research citations point at are worth headlining; an upload
  // pack that contributed vector hits is real grounding too, but it is not "research".
  const researchPacks = packs.filter((p) => p.kind === "research")
  const headline = researchPacks[0] || packs[0] || null
  const degraded = researchPacks.some((p) => p.is_disabled || p.is_stale)

  return (
    <section
      className={`rounded-lg border p-3 ${
        research
          ? "bg-violet-500/[0.07] border-violet-500/20"
          : "bg-[#18221d] border-[#3a4a40]/20"
      }`}
    >
      <div className="flex items-start gap-2.5">
        {research ? (
          <BrainCircuit className="w-4 h-4 text-violet-300 mt-0.5 shrink-0" />
        ) : (
          <FileText className="w-4 h-4 text-on-surface-variant mt-0.5 shrink-0" />
        )}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded ${
                research ? "text-violet-300 bg-violet-500/15" : "text-on-surface-variant bg-[#0f1714]"
              }`}
            >
              {research ? "research grounded" : "standard generation"}
            </span>
            {headline?.pinned_version && (
              <span className="text-sm font-medium text-on-surface">
                {headline.name?.replace(/^research:/, "").replace(/@.*$/, "").trim() || "pack"}{" "}
                <span className="text-on-surface-variant">@ {headline.pinned_version}</span>
              </span>
            )}
          </div>

          {research ? (
            <>
              <p className="mt-1.5 text-sm text-on-surface-variant">
                {prov.research_citation_count} research{" "}
                {prov.research_citation_count === 1 ? "citation" : "citations"}
                {" · "}
                {prov.evidence_chunk_count} evidence{" "}
                {prov.evidence_chunk_count === 1 ? "chunk" : "chunks"}
                {prov.citation_total !== prov.research_citation_count &&
                  ` · ${prov.citation_total} citations total`}
              </p>
              <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-on-surface-variant">
                {headline?.license && <span>licence {headline.license}</span>}
                {headline?.trust_tier != null && <span>trust tier {headline.trust_tier}</span>}
                {headline?.chunk_count != null && <span>pack holds {headline.chunk_count} chunks</span>}
                {headline?.status && <span>pack {headline.status}</span>}
              </div>
              {headline?.source_url && (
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
                // This is the genuinely confusing state: the content WAS research-grounded,
                // but a regeneration now would ground differently. Saying so beats letting an
                // admin conclude the badge is wrong.
                <p className="mt-2 flex items-start gap-1.5 text-xs text-amber-300">
                  <AlertTriangle className="w-3.5 h-3.5 mt-px shrink-0" />
                  {researchPacks.some((p) => p.is_disabled)
                    ? "This pack is now disabled — regenerating will NOT use it."
                    : "This pack is marked stale — its pinned version has moved on."}
                </p>
              )}
            </>
          ) : (
            <>
              <p className="mt-1.5 text-sm text-on-surface-variant">
                No research pack grounded this content — it was generated from the lesson seed
                {prov.citation_total > 0 && ` (${prov.citation_total} non-research citations)`}.
              </p>
              {!prov.research_enabled && (
                // Attribute the cause correctly. `research_enabled` is the RESOLVED state, so
                // blaming the env flag whenever it is false would misreport the far more common
                // case of an admin simply not having turned research on.
                <p data-testid="grounding-inactive-reason" className="mt-1 text-xs text-on-surface-variant">
                  {prov.research_kill_switch
                    ? <>Research is disabled platform-wide by the operator kill switch (<code>RESEARCH_ENABLED=false</code>).</>
                    : prov.research_reason === "platform_disabled"
                      ? "Research is turned off in platform settings."
                      : prov.research_reason === "no_pack"
                        ? "This Learning Path has no research pack."
                        : "Research is not active."}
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
        </div>
      </div>
    </section>
  )
}
