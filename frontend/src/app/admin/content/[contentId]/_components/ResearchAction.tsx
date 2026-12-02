/*
 * Praxis924 — admin: per-lesson research-grounded generation action.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import Link from "next/link"
import { BrainCircuit, Loader2, ArrowRight, ShieldAlert, CheckCircle2, RefreshCw } from "lucide-react"
import { FrameworkResearch } from "../../../../../services/admin-service"
import {
  resolveResearchState,
  unavailableReason,
} from "../../../frameworks/[fwId]/_lib/research-state"
import { LessonBusy } from "../_hooks/useLesson"

/**
 * "Research & Generate" for one lesson, and — when research is not available — an actionable
 * route to fixing that rather than a dead end.
 *
 * The dead end is the specific failure this closes. A lesson page that simply omits a research
 * option when no pack exists leaves an admin with nothing to click and no idea why, which is
 * how a switched-off feature came to be read as a broken one. Every unavailable state here
 * either explains itself and links to the Learning Path's research controls, or (for the
 * operator kill switch) says plainly that it cannot be fixed from the console.
 *
 * The six states come from `resolveResearchState`, reused rather than re-derived: a second
 * vocabulary for the same states is how two surfaces start disagreeing about what is usable.
 */
export function ResearchAction({
  research,
  researchError = false,
  alreadyGrounded = false,
  frameworkId,
  busy,
  onResearchGenerate,
}: {
  research: FrameworkResearch | null
  /** True when the research state could not be loaded. Rendered explicitly rather than as an
   *  absent panel — an absent panel is indistinguishable from "no research here". */
  researchError?: boolean
  /** True when THIS lesson's content is already research-grounded (provenance `mode`).
   *  Without it the panel offers "Research & Generate" to a lesson that has already been
   *  generated with research, which reads as "research is still pending" — the button is an
   *  action, but next to an unchanged label it looks like a status. */
  alreadyGrounded?: boolean
  frameworkId?: string | null
  busy: LessonBusy
  onResearchGenerate: () => void
}) {
  if (researchError) {
    return (
      <div
        data-testid="lesson-research-error"
        className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-sm text-amber-200"
      >
        Could not load this Learning Path&apos;s research state. Standard generation is
        unaffected; reload to try again.
      </div>
    )
  }
  // Provenance and research state load independently of the lesson; render nothing until the
  // framework's state is known rather than flashing a "no research" claim that may be wrong.
  if (!research) return null

  const verdict = resolveResearchState(research)
  const running = busy === "research"
  const packHref = frameworkId ? `/admin/frameworks/${frameworkId}#research` : null

  if (verdict.state === "usable") {
    const version = verdict.pack?.pinned_version
    const chunks = verdict.pack?.chunk_count
    // ONE coherent row (polish pass 3, points 3+6+7): text and button grouped in a single
    // bordered container instead of floating apart with `ml-auto`, and the button itself is
    // now a subtle bordered control (a small violet ICON is still the "this is research"
    // identity marker) rather than a saturated violet fill competing with the green primary
    // actions elsewhere on the page. The two REQUIRED phrases real e2e specs assert on
    // (`already generated with research`, `research grounded`) are kept verbatim.
    return (
      <div
        data-testid="lesson-research-available"
        data-already-grounded={alreadyGrounded ? "true" : "false"}
        className="flex items-center gap-3 flex-wrap rounded-lg border border-[#3a4a40]/25 bg-[#15201a] px-3 py-2"
      >
        {alreadyGrounded ? (
          <CheckCircle2 className="w-4 h-4 text-violet-300/80 shrink-0" />
        ) : (
          <BrainCircuit className="w-4 h-4 text-violet-300/80 shrink-0" />
        )}
        <div className="min-w-0">
          <p className="text-sm text-on-surface">
            {alreadyGrounded ? (
              <>
                Research grounded ✓ — already generated with research
                {version ? <> (<span className="font-mono text-violet-200">{version}</span>)</> : null}
                {typeof chunks === "number" ? (
                  <> · {chunks} evidence {chunks === 1 ? "chunk" : "chunks"}</>
                ) : null}
              </>
            ) : (
              <>
                {/* This is the "research exists, but THIS lesson hasn't used it" case — the
                    pack is usable, `alreadyGrounded` (this lesson's own citations) is false. */}
                ⚠ Research available{version ? <> · <span className="font-mono text-violet-200">{version}</span></> : null}
                {typeof chunks === "number" ? <> · {chunks} evidence {chunks === 1 ? "chunk" : "chunks"}</> : null}
                {verdict.stale ? " (stale)" : ""}
              </>
            )}
          </p>
          <p className="text-[11px] text-on-surface-variant">
            {alreadyGrounded ? "Regenerating uses the same research pack" : "Uses this Learning Path's research pack"}
          </p>
        </div>
        <button
          data-testid="lesson-research-generate"
          onClick={onResearchGenerate}
          disabled={!!busy}
          className="ml-auto h-8 px-3 inline-flex items-center gap-1.5 text-xs font-bold rounded-lg border border-[#3a4a40]/40 text-on-surface-variant hover:text-violet-200 hover:border-violet-500/40 transition-all disabled:opacity-60"
        >
          {running ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : alreadyGrounded ? (
            <RefreshCw className="w-3.5 h-3.5" />
          ) : (
            <BrainCircuit className="w-3.5 h-3.5" />
          )}
          {alreadyGrounded ? "Regenerate with Research" : "Research & Generate"}
        </button>
      </div>
    )
  }

  // Unavailable. The kill switch is the one state an admin cannot act on, so it gets no
  // call-to-action — offering one would be a button that cannot work.
  const killSwitch = verdict.state === "disabled-globally"

  // Compact one-liner: "Research: Standard" already says everything most lessons need
  // (design pass 2, point 5) — the reason it's unavailable is one short inline phrase, not
  // its own paragraph, and the fix-it link (when there is one) sits right next to it.
  return (
    <div
      data-testid="lesson-research-unavailable"
      data-research-state={verdict.state}
      className="flex items-center gap-2.5 flex-wrap rounded-lg border border-[#3a4a40]/25 bg-[#15201a] px-3 py-2"
    >
      {killSwitch ? (
        <ShieldAlert className="w-4 h-4 text-amber-300 shrink-0" />
      ) : (
        <BrainCircuit className="w-4 h-4 text-on-surface-variant shrink-0" />
      )}
      <span className="text-sm text-on-surface-variant">
        Research: Standard —{" "}
        <span data-testid="lesson-research-reason">{unavailableReason(verdict)}</span>
      </span>
      {!killSwitch && packHref && (
        <Link
          data-testid="lesson-research-setup-link"
          href={packHref}
          className="ml-auto h-8 px-3 inline-flex items-center gap-1.5 bg-[#0f1714] text-on-surface border border-[#3a4a40]/40 text-xs font-bold rounded-lg hover:border-primary/40 transition-all"
        >
          {verdict.state === "no-pack" ? "Set up AI sources" : "Open AI sources"}
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      )}
    </div>
  )
}
