/*
 * Praxis924 — learner-facing citation display filtering (presentation layer only).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The research pipeline sometimes ingests a whole documentation PAGE, including its nav/
 * footer boilerplate ("genindex", "Report a bug", "Improve this page", ...) as its own
 * chunk — each becomes a real, stored citation with that literal text as `source_name`.
 * This is a presentation-layer fix ONLY: it decides what a LEARNER sees, never what's
 * stored. Nothing here deletes a citation, re-ranks retrieval, or touches provenance —
 * `lesson.citations` (and its `/admin` view) are completely unaffected. A real fix to stop
 * ingesting this boilerplate in the first place belongs in the research pipeline, tracked
 * separately (docs/backlog.md).
 */
import { Citation } from "../services/admin-service"

/** Known Sphinx/doc-site nav & footer boilerplate — exact match, case-insensitive, on the
 * WHOLE source_name. Deliberately a short, precise denylist rather than a broad heuristic:
 * a false positive here hides a real citation from a learner, which is worse than an
 * occasional missed noise entry. */
const NOISE_SOURCE_NAMES = new Set([
  "genindex", "modindex", "search", "index",
  "report a bug", "improve this page", "show source", "edit on github",
  "quick search", "previous", "next", "built with sphinx", "© copyright",
]);

function isNoiseSource(name?: string | null): boolean {
  if (!name) return false
  return NOISE_SOURCE_NAMES.has(name.trim().toLowerCase())
}

export type CitationSummary = {
  /** Citations worth showing a learner at all — noise entries removed. */
  visible: Citation[]
  /** The first visible citation's source name, or null if nothing is visible. */
  primaryName: string | null
  /** How many OTHER visible citations exist beyond the primary one (0 if <= 1 total). */
  moreCount: number
}

/** Filters obvious nav/footer noise and reduces the rest to "[Primary Source] [+N more]" —
 * the compact form a learner actually wants; the full list is still available by expanding,
 * unchanged from today's per-citation rendering. */
export function summarizeCitations(citations: Citation[]): CitationSummary {
  const visible = citations.filter((c) => !isNoiseSource(c.source_name))
  return {
    visible,
    primaryName: visible[0]?.source_name || (visible.length > 0 ? "Source" : null),
    moreCount: Math.max(0, visible.length - 1),
  }
}
