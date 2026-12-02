/*
 * Praxis924 — shared status / level badges for lessons.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { Loader2 } from "lucide-react"
import type { ContentStatus, GenerationStatus, LessonLevel } from "../services/admin-service"

const BASE = "text-[10px] uppercase tracking-wider px-2 py-1 rounded inline-flex items-center gap-1"

export const STATUS_STYLES: Record<string, string> = {
  draft: "text-slate-300 bg-slate-500/15",
  optimized: "text-amber-300 bg-amber-500/15",
  published: "text-emerald-300 bg-emerald-500/15",
}
export const GEN_STYLES: Record<string, string> = {
  pending: "text-slate-300 bg-slate-500/15",
  generating: "text-sky-300 bg-sky-500/15",
  generated: "text-emerald-300 bg-emerald-500/15",
  failed: "text-red-300 bg-red-500/15",
}
export const LEVEL_STYLES: Record<string, string> = {
  basic: "text-emerald-300 bg-emerald-500/10",
  intermediate: "text-amber-300 bg-amber-500/10",
  advanced: "text-rose-300 bg-rose-500/10",
}

export function LevelBadge({ level }: { level: LessonLevel | string }) {
  return <span className={`${BASE} ${LEVEL_STYLES[level] || "text-on-surface-variant bg-[#0f1714]"}`}>{level}</span>
}

export function GenBadge({ status }: { status: GenerationStatus | string }) {
  return (
    <span className={`${BASE} ${GEN_STYLES[status] || ""}`}>
      {status === "generating" && <Loader2 className="w-3 h-3 animate-spin" />}
      {status}
    </span>
  )
}

export function StatusBadge({ status }: { status: ContentStatus | string }) {
  return <span className={`${BASE} ${STATUS_STYLES[status] || ""}`}>{status}</span>
}

/**
 * How the lesson was GROUNDED — deliberately a different question from the other three
 * badges, which is why it gets its own colour family (violet) rather than reusing the
 * generation/status greens. `generated` says the pipeline ran; `published` says learners can
 * see it; this says what the pipeline was given to work from.
 *
 * Renders nothing until provenance has loaded: guessing "standard" while the request is in
 * flight would show every research lesson as ungrounded for a moment, which is worse than
 * showing no badge at all.
 */
export function GroundingBadge({ mode }: { mode?: "research" | "standard" | string | null }) {
  if (!mode) return null
  const research = mode === "research"
  return (
    <span
      className={`${BASE} ${research ? "text-violet-300 bg-violet-500/15" : "text-on-surface-variant bg-[#0f1714]"}`}
      title={
        research
          ? "Generated from a research pack — see the Grounding panel for the pack, version and evidence count"
          : "Generated from the lesson seed (no research pack grounded this content)"
      }
    >
      {research ? "🧠 research grounded" : "standard generation"}
    </span>
  )
}
