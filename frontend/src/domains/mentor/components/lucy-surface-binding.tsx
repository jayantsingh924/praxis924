/*
 * Praxis924 — keeps Lucy's context true as the learner moves.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Renders nothing. It exists because grammar §6.3 makes every Lucy state a CLAIM —
 * `attending` asserts a real object of work, and the surface decides what the language
 * register is even allowed to do. Something has to keep those claims honest, or the
 * guards in domains/mentor/lib/lucy-state.ts are enforcing against stale facts.
 *
 * It binds facts, and it moves Lucy between `present` and `attending` — because a
 * lesson opening genuinely IS the work presenting an object of attention, and the
 * trigger is `work`, never a timer (T-4). That is not navigation being made into an
 * occasion: TR-3 forbids a transition moving Lucy toward the CENTRE of attention, and
 * orientation is not a claim on attention. It is the opposite — §6.3 makes orientation
 * a claim about what she is attending to, so leaving her `present` while a lesson is
 * open would make the body register silently false.
 */
"use client"

import { useEffect } from "react"
import { usePathname } from "next/navigation"

import { useLucyStore } from "../store/use-lucy-store"
import { useUIStore } from "@/shared/store/use-ui-store"
import type { Surface } from "../lib/lucy-state"

/**
 * Route → surface. Conservative by construction: where this cannot tell whether the
 * learner is mid-attempt, it says `task`, which is the MORE restrictive answer
 * (T-2 forbids emission mid-task). Guessing `boundary` would license Lucy to speak
 * into the middle of someone's work, so the uncertain case must fail closed.
 */
function surfaceFor(pathname: string | null): Surface {
  const p = pathname || ""

  // The practice workspace is where attempts are composed and graded. Until the page
  // itself declares assessment vs between-attempts (see the note below), the whole
  // surface is treated as `task`: no Lucy-initiated statements at all.
  if (p.startsWith("/practice/")) return "task"

  // Reading a lesson is not composing. Natural pauses here are boundaries, so Lucy
  // may speak — subject to every other guard.
  if (p.startsWith("/learn/lessons/")) return "boundary"

  // Lucy's own page is a conversation: turn boundaries throughout.
  if (p.startsWith("/chat")) return "boundary"

  return "idle"
}

export function LucySurfaceBinding() {
  const pathname = usePathname()
  const activeLessonId = useUIStore((s) => s.activeLessonId)
  const setSurface = useLucyStore((s) => s.setSurface)
  const setObject = useLucyStore((s) => s.setObject)

  useEffect(() => {
    setSurface(surfaceFor(pathname))
  }, [pathname, setSurface])

  // Surfaces that declare their own object of attention. This binding must NOT touch
  // them.
  //
  // Found by the second behavioural walk: the practice workspace set
  // `attending/preparing` on mount and this effect immediately reset it to
  // `present/none`, because `activeLessonId` is only ever set by the lesson viewer.
  // Two places were driving one body register with different views of the world, and
  // the last writer won. A surface that knows what the learner is working on is the
  // authority for that surface; this binding only owns the lesson viewer.
  const selfManaged = pathname?.startsWith("/practice/") ?? false

  useEffect(() => {
    if (selfManaged) return

    // An open lesson is a genuine object of work, so `attending` has something true to
    // assert. `following` marks the intent: Lucy is tracking what the learner is on,
    // not observing them. (Intent is recorded, not yet used to drive motion — the
    // Intent layer belongs to Phase 6, after Q1–Q3 return.)
    setObject(!!activeLessonId, activeLessonId ? "following" : "observing")

    // The fact must be set BEFORE the transition: canBody() refuses `attending` when
    // no object exists (§6.3), so ordering here is load-bearing, not incidental.
    const lucy = useLucyStore.getState()
    if (activeLessonId) lucy.toAttending("following", "work")
    else lucy.toPresent("work")
  }, [activeLessonId, setObject, selfManaged])

  return null
}

/*
 * NOT WIRED YET, and deliberately not faked:
 *
 *   `assessment` — C-4 requires the language and celebration registers to go silent
 *   while capability is being measured, because celebration contaminates measurement.
 *   Only the practice/challenge page knows when a graded attempt is actually in
 *   flight; inferring it from the URL would be a guess, and a wrong guess here means
 *   Lucy speaks during measurement. Treating the whole practice surface as `task`
 *   already blocks Lucy-initiated statements there, so the conservative default holds
 *   the line until the page declares it explicitly via setSurface("assessment").
 *
 *   S-3 — the struggle/floundering boundary is register #7, an OPEN EXPERIMENT. There
 *   is no validated interval (B5), so nothing here may exit `waiting` on a timer. Any
 *   implementation that does is a labelled approximation under C8, not the real
 *   distinction — see docs/product/lucy-validation-plan.md Q3.
 */
