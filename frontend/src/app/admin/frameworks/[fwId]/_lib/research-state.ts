/*
 * Praxis924 — admin: resolve one Learning Path's research state into a single verdict.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

import { FrameworkResearch, ResearchPack } from "../../../../../services/admin-service"

/**
 * The six states a Learning Path's research can be in, in the order they are resolved.
 *
 * Collapsing these into one "no research" message is the exact ambiguity the run counters
 * exist to resolve: an over-filtering licence rule and a genuinely thin corpus look
 * IDENTICAL from the outside, so the feature gets written off as "research doesn't help"
 * when one rejection rule is actually at fault.
 */
export type ResearchState =
  | "disabled-globally" // RESEARCH_ENABLED off — no pack can ground anything
  | "no-pack"           // nothing built yet
  | "failed"            // the most recent build failed
  | "building"          // a run is in flight, or the pack is not `ready` yet
  | "pack-disabled"     // a usable pack exists but the path's kill switch is off
  | "usable"            // generation will ground in this pack

export interface ResearchVerdict {
  state: ResearchState
  /** The pack generation would actually pick, when there is one. */
  pack: ResearchPack | null
  /** True only for `usable`. Stale packs ARE usable — outdated evidence beats a seed. */
  grounded: boolean
  stale: boolean
}

const TERMINAL_RUN_STATUSES = ["completed", "failed"]

/** Whether a build is still in flight. Absent/unknown status counts as NOT running, so a
 *  missing run can never wedge the UI into a permanent "building" spinner. */
export function isRunInFlight(status?: string | null): boolean {
  if (!status) return false
  return !TERMINAL_RUN_STATUSES.includes(status)
}

/**
 * Resolve the verdict. Order matters and is not arbitrary:
 *
 *  1. `research_enabled` first — with it off, every pack below is inert, so reporting on
 *     packs would describe grounding that cannot happen.
 *  2. an in-flight run outranks a stale/failed *previous* run, because the thing the admin
 *     is watching is the current build.
 *  3. `active_pack_id` is the backend's own answer to "which pack would ground a lesson
 *     right now" (ready, not disabled, freshest first) — it is never recomputed here, so
 *     the UI cannot disagree with the workflow about what is usable.
 */
export function resolveResearchState(research: FrameworkResearch | null): ResearchVerdict {
  const none: ResearchVerdict = { state: "no-pack", pack: null, grounded: false, stale: false }
  if (!research) return none

  if (!research.research_enabled) {
    return { ...none, state: "disabled-globally" }
  }

  const packs = research.packs || []
  const active = research.active_pack_id
    ? packs.find((p) => p.id === research.active_pack_id) || null
    : null

  // A build in flight outranks whatever the previous run left behind.
  if (isRunInFlight(research.latest_run?.status)) {
    return { state: "building", pack: active, grounded: false, stale: false }
  }

  if (active) {
    return { state: "usable", pack: active, grounded: true, stale: !!active.is_stale }
  }

  // No active pack. Distinguish WHY, because each has a different next action.
  const researchPacks = packs.filter((p) => !!p)
  const disabled = researchPacks.find((p) => p.is_disabled)
  const notReady = researchPacks.find((p) => p.status !== "ready" && !p.is_disabled)

  if (research.latest_run?.status === "failed") {
    return { state: "failed", pack: null, grounded: false, stale: false }
  }
  // A pack that exists but is not `ready` and has no failed run is still being written.
  if (notReady) {
    return { state: "building", pack: notReady, grounded: false, stale: false }
  }
  if (disabled) {
    return { state: "pack-disabled", pack: disabled, grounded: false, stale: false }
  }
  return none
}

/** Whether the UI should keep polling. Never poll when research is off platform-wide —
 *  the state cannot change from the admin console in that case. */
export function shouldPoll(verdict: ResearchVerdict): boolean {
  return verdict.state === "building"
}

/** One-line explanation of why generation will NOT use research, for the states where it
 *  won't. Returns null when it will — the caller renders the grounded case itself. */
export function unavailableReason(verdict: ResearchVerdict): string | null {
  switch (verdict.state) {
    case "usable":
      return null
    case "disabled-globally":
      return "Research is turned off platform-wide, so no pack can ground a lesson."
    case "no-pack":
      return "No research pack has been built for this Learning Path yet."
    case "failed":
      return "The last research build failed, so there is no pack to ground with."
    case "building":
      return "The research pack is still being built. Lessons generated now use standard grounding."
    case "pack-disabled":
      return "External trusted sources are turned off for this Learning Path."
  }
}
