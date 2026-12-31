/*
 * Praxis924 — the way onward at the foot of every lesson screen.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import { ArrowLeft, ArrowRight } from "lucide-react"
import { JOURNEY_ACTS } from "@/domains/mentor/lib/lucy-voice"
import { dashboardPrimaryHref, mark, type NextAction } from "../../api/journey-service"

const BASE = "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 text-sm font-bold transition-colors"
export const LOUD = `${BASE} bg-primary-container text-on-primary-container hover:bg-primary`
export const QUIET = `${BASE} border border-[#3a4a40]/40 text-on-surface-variant hover:border-primary/40 hover:text-on-surface`

/** The Journey Authority's act as a link to where it happens. */
export function ActLink({ action, lessonId }: { action: NextAction; lessonId: string }) {
  return (
    <Link href={dashboardPrimaryHref(action.act, action.lesson_id ?? lessonId)} {...mark(true, action.act)} className={LOUD}>
      {JOURNEY_ACTS[action.act].cta} <ArrowRight className="w-4 h-4" />
    </Link>
  )
}

/** `nextAct`: the act that Next leads to. It makes Next the page's one primary control. */
export function StepFooter({
  back, next, nextAct, loud, children,
}: {
  back?: { label: string; onGo: () => void }
  next?: { label: string; onGo: () => void }
  nextAct?: NextAction | null
  /** For a guest, who has no act: Next is simply the way forward. */
  loud?: boolean
  /** The screen's own primary control, when Next is not it. */
  children?: React.ReactNode
}) {
  return (
    <div className="flex flex-wrap items-center gap-3 border-t border-[#3a4a40]/20 pt-5">
      {back && (
        <button type="button" onClick={back.onGo} className={QUIET}>
          <ArrowLeft className="w-4 h-4" /> {back.label}
        </button>
      )}
      <div className="ml-auto flex flex-wrap items-center justify-end gap-3">
        {next && (
          <button type="button" onClick={next.onGo} {...mark(!!nextAct, nextAct?.act)} className={nextAct || loud ? LOUD : QUIET}>
            {next.label} <ArrowRight className="w-4 h-4" />
          </button>
        )}
        {children}
      </div>
    </div>
  )
}

/** Previous and next lesson. Never the primary control here; when the act is "next lesson", ActLink says so. */
export function LessonNeighbors({
  prev, next,
}: {
  prev: { id: string; title: string } | null
  next: { id: string; title: string } | null
}) {
  if (!prev && !next) return null
  const card = "min-w-0 flex-1 rounded-xl border border-[#3a4a40]/30 px-4 py-3 transition-colors hover:bg-[#233029]"
  return (
    <div className="flex flex-col gap-3 sm:flex-row">
      {prev && (
        <Link href={`/learn/lessons/${prev.id}`} className={card}>
          <span className="block text-xs text-on-surface-variant">Previous lesson</span>
          <span className="mt-0.5 block truncate text-sm font-semibold text-on-surface">{prev.title}</span>
        </Link>
      )}
      {next && (
        <Link href={`/learn/lessons/${next.id}`} className={`${card} sm:text-right`}>
          <span className="block text-xs text-on-surface-variant">Next lesson</span>
          <span className="mt-0.5 block truncate text-sm font-semibold text-on-surface">{next.title}</span>
        </Link>
      )}
    </div>
  )
}
