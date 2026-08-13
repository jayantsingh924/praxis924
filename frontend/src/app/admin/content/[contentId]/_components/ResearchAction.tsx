/*
 * Praxis924 — admin: per-lesson research-grounded generation action.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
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
    return (
      <div
        data-testid="lesson-research-available"
        data-already-grounded={alreadyGrounded ? "true" : "false"}
        className="rounded-lg bg-violet-500/[0.07] border border-violet-500/20 p-3"
      >
        <div className="flex items-start gap-2.5">
          {alreadyGrounded ? (
            <CheckCircle2 className="w-4 h-4 text-violet-300 mt-0.5 shrink-0" />
          ) : (
            <BrainCircuit className="w-4 h-4 text-violet-300 mt-0.5 shrink-0" />
          )}
          <div className="flex-1 min-w-0">
            {alreadyGrounded ? (
              <>
                <p className="text-sm text-on-surface font-medium">Research grounded ✓</p>
                <p className="mt-1 text-xs text-on-surface-variant">
                  This lesson&apos;s current content was already generated with research
                  {version ? (
                    <>
                      {" "}
                      from the pack pinned to{" "}
                      <span className="font-mono text-violet-200">{version}</span>
                    </>
                  ) : null}
                  . Nothing further is needed — regenerate only to pick up a rebuilt pack or to
                  retry the writing. A published lesson still produces a draft.
                </p>
              </>
            ) : (
              <>
                <p className="text-sm text-on-surface">
                  This Learning Path has a research pack
                  {version ? (
                    <>
                      {" "}
                      pinned to{" "}
                      <span className="font-mono text-violet-200">{version}</span>
                    </>
                  ) : null}
                  {verdict.stale ? " (stale — still used, down-ranked)" : ""}.
                </p>
                <p className="mt-1 text-xs text-on-surface-variant">
                  Research &amp; Generate grounds the four sections and the exercises in that
                  pack&apos;s evidence. Same workflow, same draft-first rules — only the grounding
                  differs.
                </p>
              </>
            )}
            <button
              data-testid="lesson-research-generate"
              onClick={onResearchGenerate}
              disabled={!!busy}
              className={`mt-3 h-9 px-4 inline-flex items-center gap-2 text-sm font-bold rounded-lg transition-all disabled:opacity-60 ${
                alreadyGrounded
                  ? "bg-[#0f1714] text-violet-200 border border-violet-500/30 hover:bg-violet-500/15"
                  : "bg-violet-500/20 text-violet-100 border border-violet-500/30 hover:bg-violet-500/30"
              }`}
            >
              {running ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : alreadyGrounded ? (
                <RefreshCw className="w-4 h-4" />
              ) : (
                <BrainCircuit className="w-4 h-4" />
              )}
              {alreadyGrounded ? "Regenerate with Research" : "Research & Generate"}
            </button>
          </div>
        </div>
      </div>
    )
  }

  // Unavailable. The kill switch is the one state an admin cannot act on, so it gets no
  // call-to-action — offering one would be a button that cannot work.
  const killSwitch = verdict.state === "disabled-globally"

  return (
    <div
      data-testid="lesson-research-unavailable"
      data-research-state={verdict.state}
      className="rounded-lg bg-[#18221d] border border-[#3a4a40]/20 p-3"
    >
      <div className="flex items-start gap-2.5">
        {killSwitch ? (
          <ShieldAlert className="w-4 h-4 text-amber-300 mt-0.5 shrink-0" />
        ) : (
          <BrainCircuit className="w-4 h-4 text-on-surface-variant mt-0.5 shrink-0" />
        )}
        <div className="flex-1 min-w-0">
          <p className="text-sm text-on-surface">Research grounding is not available yet</p>
          <p data-testid="lesson-research-reason" className="mt-1 text-xs text-on-surface-variant">
            {unavailableReason(verdict)}
          </p>
          {killSwitch ? (
            <p className="mt-2 text-xs text-amber-200">
              An operator has turned research off platform-wide. This cannot be changed from the
              admin console.
            </p>
          ) : (
            packHref && (
              <Link
                data-testid="lesson-research-setup-link"
                href={packHref}
                className="mt-3 h-9 px-4 inline-flex items-center gap-2 bg-[#0f1714] text-on-surface border border-[#3a4a40]/40 text-sm font-bold rounded-lg hover:border-primary/40 transition-all"
              >
                {verdict.state === "no-pack" ? "Set up AI sources" : "Open AI sources"}
                <ArrowRight className="w-4 h-4" />
              </Link>
            )
          )}
          <p className="mt-2 text-[11px] text-on-surface-variant/70">
            Standard generation stays available above.
          </p>
        </div>
      </div>
    </div>
  )
}
