/*
 * Praxis924 — admin: official-documentation source card for one Learning Path.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { Loader2, RefreshCw, Info, BookOpen } from "lucide-react"
import { Modal } from "../../../../../components/ui/modal"
import { UseResearch } from "../_hooks/useResearch"
import { unavailableReason } from "../_lib/research-state"

/** One labelled counter. Kept tiny so a row of them wraps on a phone. */
function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="min-w-[84px]">
      <p className="text-sm font-bold text-on-surface tabular-nums">{value}</p>
      <p className="text-[10px] uppercase tracking-wider text-on-surface-variant">{label}</p>
    </div>
  )
}

/**
 * A STATUS CARD, not a form.
 *
 * An admin needs two things at a glance: is this source ready, and what do I press. Everything
 * else — the six run counters, the version pin, the use-these-sources switch — is diagnostics or
 * a power option, and lives behind `ⓘ Details`.
 *
 * The counters are kept rather than deleted because they are the only way to distinguish a
 * genuinely thin corpus from an over-strict licence gate (Python Basics admitted 2 of 24 sources
 * → 6 chunks; React 4 of 24 → 50). An admin who never asks that question should never see them.
 */
export function ResearchPanel({ research: r }: { research: UseResearch }) {
  const { verdict, research, loading, building, togglingId } = r
  const [version, setVersion] = useState("")
  const [detailsOpen, setDetailsOpen] = useState(false)

  const run = research?.latest_run || null
  const pack = verdict.pack
  const ready = verdict.state === "usable"
  const killed = verdict.state === "disabled-globally"
  const canBuild = !killed && verdict.state !== "building"

  const badge = loading
    ? { text: "checking", cls: "bg-[#0f1714] text-on-surface-variant" }
    : ready
      ? { text: "ready", cls: "bg-emerald-500/15 text-emerald-300" }
      : verdict.state === "building"
        ? { text: "building", cls: "bg-sky-500/15 text-sky-300" }
        : verdict.state === "failed"
          ? { text: "failed", cls: "bg-red-500/15 text-red-300" }
          : verdict.state === "pack-disabled"
            ? { text: "turned off", cls: "bg-amber-500/15 text-amber-300" }
            : killed
              ? { text: "unavailable", cls: "bg-amber-500/15 text-amber-300" }
              : { text: "not added", cls: "bg-[#0f1714] text-on-surface-variant" }

  // Facts, not sentences: "6 chunks · v0.115".
  const meta = ready
    ? [
        `${pack?.chunk_count ?? 0} chunk${(pack?.chunk_count ?? 0) === 1 ? "" : "s"}`,
        pack?.pinned_version ? `v${pack.pinned_version}` : null,
        verdict.stale ? "version moved on" : null,
      ]
        .filter(Boolean)
        .join(" · ")
    : null

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <BookOpen className="w-4 h-4 text-violet-300 shrink-0" />
          <h3 className="text-sm font-bold text-on-surface truncate">Official documentation</h3>
        </div>
        <span
          data-testid="research-status"
          className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded shrink-0 ${badge.cls}`}
        >
          {badge.text}
        </span>
      </div>

      <p className="mt-2 text-xs text-on-surface-variant">
        Official, version-pinned docs. Praxis fetches these — you upload nothing.
      </p>

      {meta ? (
        <p data-testid="research-meta" className="mt-2 text-xs font-mono text-violet-200">
          {meta}
        </p>
      ) : (
        !loading && (
          <p className="mt-2 text-xs text-on-surface-variant/80">
            {unavailableReason(verdict) || "Nothing built yet."}
          </p>
        )
      )}

      {/* The run's own error, when the backend recorded one — "failed" with no reason forces
          a trip into Details to find a clue that a network/provider failure may not even leave
          in the counters. */}
      {verdict.state === "failed" && run?.error && (
        <p data-testid="research-error" className="mt-2 text-xs text-red-300">
          {run.error}
        </p>
      )}

      {/* Actions pinned to the bottom so two side-by-side cards line up regardless of body
          length — mt-auto rather than a fixed height, which would clip on a phone. */}
      <div className="mt-auto pt-4 flex items-center gap-2 flex-wrap">
        {!killed && (
          <button
            onClick={() => r.build(version)}
            disabled={!canBuild || building}
            data-testid="build-research"
            className="h-9 px-3 inline-flex items-center gap-1.5 bg-primary-container text-on-primary-container text-sm font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
          >
            {building ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RefreshCw className="w-4 h-4" />
            )}
            {verdict.state === "failed" ? "Retry" : pack ? "Refresh" : "Build"}
          </button>
        )}
        {(run || pack) && (
          <button
            onClick={() => setDetailsOpen(true)}
            data-testid="research-details-toggle"
            className="h-9 px-2.5 inline-flex items-center gap-1.5 text-xs text-on-surface-variant rounded-lg border border-[#3a4a40]/30 hover:text-primary hover:border-primary/40 transition-colors"
          >
            <Info className="w-3.5 h-3.5" /> Details
          </button>
        )}
      </div>

      {detailsOpen && (
        <Modal
          onClose={() => setDetailsOpen(false)}
          title="Documentation research"
          icon={<BookOpen className="w-5 h-5 text-violet-300" />}
        >
          <div data-testid="research-details" className="space-y-5">
            {run && (
              <div>
                <p className="text-xs uppercase tracking-wider text-on-surface-variant mb-2">
                  Last build
                </p>
                <div className="rounded-lg bg-[#0f1714] border border-[#3a4a40]/20 p-3 flex flex-wrap gap-x-6 gap-y-3">
                  <Stat label="discovered" value={run.sources_discovered} />
                  <Stat label="admitted" value={run.sources_admitted} />
                  <Stat label="chunks" value={run.chunks_stored} />
                  <Stat label="pre-gate rej." value={run.pre_gate_rejected} />
                  <Stat label="fetch failed" value={run.fetch_failed} />
                  <Stat label="licence rej." value={run.license_rejected} />
                </div>
                <p className="mt-2 text-xs text-on-surface-variant">
                  A low <strong className="text-on-surface">admitted</strong> count against a high{" "}
                  <strong className="text-on-surface">discovered</strong> count means the licence or
                  pre-gate rules rejected most of what was found — not that the topic has no
                  documentation.
                </p>
              </div>
            )}

            <div>
              <label
                htmlFor="research-version"
                className="block text-xs uppercase tracking-wider text-on-surface-variant mb-1.5"
              >
                Pin to a version, then rebuild
              </label>
              <div className="flex items-end gap-2 flex-wrap">
                <input
                  id="research-version"
                  value={version}
                  onChange={(e) => setVersion(e.target.value)}
                  placeholder="e.g. 0.115"
                  className="h-10 w-full sm:w-40 px-3 rounded-lg bg-[#0f1714] border border-[#3a4a40]/30 text-sm text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:border-violet-400/50"
                />
                <button
                  onClick={() => r.build(version)}
                  disabled={!canBuild || building}
                  className="h-10 px-4 inline-flex items-center gap-2 bg-primary-container text-on-primary-container text-sm font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
                >
                  {building ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <RefreshCw className="w-4 h-4" />
                  )}
                  Rebuild
                </button>
              </div>
              <p className="mt-1.5 text-xs text-on-surface-variant">
                Rebuilding at the same version reuses the existing pack and spends nothing.
              </p>
            </div>

            {pack && (
              <label className="flex items-start gap-2 text-xs text-on-surface-variant">
                <input
                  type="checkbox"
                  checked={!pack.is_disabled}
                  disabled={togglingId === pack.id}
                  onChange={() => r.setTrustedSources(!!pack.is_disabled)}
                  className="mt-0.5 w-4 h-4 accent-violet-400"
                />
                <span>
                  <strong className="text-on-surface">Use this source</strong> — turning it off stops
                  grounding without deleting the evidence; re-enabling needs no rebuild.
                </span>
              </label>
            )}
          </div>
        </Modal>
      )}
    </div>
  )
}
