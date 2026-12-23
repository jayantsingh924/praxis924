/*
 * Praxis924 — "your lessons aren't ready yet", said once and the same way everywhere.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Shown when a goal exists but none of its skills has a published lesson, so the learner can
 * do nothing on the page yet. It names what is being prepared, says plainly that there is
 * nothing to study or redo until then, and offers the two things that ARE useful meanwhile.
 * Used by the dashboard and the journey so the two never describe the same state differently.
 *
 * AMBER, not green (owner, 2026-12-09): the learner is BLOCKED here — green read as "all good,
 * carry on". It is not red either: nothing failed, Praxis is waiting on content. Red stays
 * for real failures (a 500, a lost answer).
 */
import Link from "next/link"
import { Hourglass, MessageSquareText, Mic } from "lucide-react"

/** ".NET, AWS Bedrock Fundamentals, Agentic AI and 1 more" */
export function skillList(skills: string[], max = 3): string {
  const shown = skills.slice(0, max)
  const more = skills.length - shown.length
  if (shown.length <= 1) return shown[0] ?? ""
  if (more > 0) return `${shown.join(", ")} and ${more} more`
  return `${shown.slice(0, -1).join(", ")} and ${shown[shown.length - 1]}`
}

export function LessonsNotReady({ skills, journeyPrimary = false, showGoalLink = true, act = "content_gap" }: {
  skills: string[]
  /** The Authority act this card renders, for the `data-journey-act` marker. */
  act?: "content_gap" | "empty_journey"
  /** Carry the dashboard's single-primary journey marker (`data-journey-primary`). */
  journeyPrimary?: boolean
  showGoalLink?: boolean
}) {
  const marker = journeyPrimary ? { "data-journey-primary": "", "data-journey-act": act } : {}
  return (
    <div
      {...marker}
      role="status"
      className="rounded-2xl border border-amber-400/40 bg-amber-400/[0.07] p-4 sm:p-5 flex items-start gap-4"
    >
      <div className="hidden sm:flex w-10 h-10 rounded-xl bg-amber-400/15 text-amber-300 items-center justify-center shrink-0">
        <Hourglass className="w-5 h-5" />
      </div>
      <div className="min-w-0 flex-1">
      <p className="text-xs font-semibold uppercase tracking-wider text-amber-300 mb-1.5">
        Waiting for lessons
      </p>
      <h3 className="font-bold text-on-surface text-title-md">Your lessons aren&apos;t ready yet</h3>
      <p className="mt-1 text-sm text-on-surface-variant">
        {skills.length > 0
          ? <>Praxis doesn&apos;t have lessons for {skillList(skills)} yet. </>
          : <>Praxis doesn&apos;t have lessons for this goal yet. </>}
        We&apos;ve let the team know you need them, and they&apos;ll appear here as soon as
        they&apos;re published.
      </p>
      <p className="mt-1 text-sm text-on-surface">
        There&apos;s nothing to study here until then, and nothing you need to redo.
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Link
          href="/chat"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-container text-on-primary-container font-bold text-sm hover:bg-primary transition-colors"
        >
          <MessageSquareText className="w-4 h-4" /> Ask Lucy about this role
        </Link>
        <Link
          href="/mock-interview"
          className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-[#3a4a40]/40 text-sm font-semibold text-on-surface hover:border-primary/40 hover:text-primary transition-colors"
        >
          <Mic className="w-4 h-4" /> Practise a mock interview
        </Link>
        {showGoalLink && (
          <Link
            href="/goal"
            className="inline-flex items-center px-3 py-2 rounded-lg text-sm font-semibold text-on-surface-variant hover:text-on-surface transition-colors"
          >
            See your goal
          </Link>
        )}
      </div>
      </div>
    </div>
  )
}
