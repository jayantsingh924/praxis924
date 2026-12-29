/*
 * Praxis924 — the FINISH MOMENT: result → (review) → breath → one next step.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Step 2D (design: docs/plans/finish-and-review-design.md, owner-approved 9.7/10).
 * It exists to close the emotional audit's headline gap: finishing a quiz used to
 * flip a header pill — "the ladder's biggest milestone rendered as a UI attribute,
 * not an event". The product was excellent at OBSERVATION moments and absent at
 * COMPLETION moments; this is the completion moment.
 *
 * OWNER RULINGS BAKED IN:
 *  · Lucy NEVER claims mastery from a quiz. She may acknowledge visible
 *    improvement — warm and unspecific ("Something clicked there"), never
 *    narrating attempt history ("you missed #4 first"), which reads as analytics.
 *  · COMPLETION BREATHES. The next step does not appear until the moment has
 *    landed (FINISH.breathMs). A CTA that arrives instantly steals the payoff.
 *  · The REVIEW WALK *is* the review act — no checkbox claiming they reviewed.
 *    Zero wrong ⇒ no review section at all (the ladder auto-satisfies it).
 *  · Exactly ONE next step. Never Practice + Challenge + Next together.
 *  · Skippable; closing stores nothing and advances nothing.
 *
 * Adds no state, fact or endpoint: the result comes from the canonical lesson
 * state, the wrong answers from the attempts read path, and finishing the walk
 * calls the review act that already exists.
 */
"use client"

import { OptionText, QuestionText } from "@/shared/ui/markdown/question-text"
import { useEffect, useRef, useState } from "react"
import Link from "next/link"

import { FocusLayer } from "@/shared/ui/focus-layer"
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { FINISH, finishImprovedLine, finishBreathLine } from "@/domains/mentor/lib/lucy-voice"
import type { Exercise } from "@/domains/curriculum/types"
import type { PriorAttempt } from "../api/progress-service"

export interface FinishNextStep {
  label: string
  onGo: () => void
}

export function FinishLayer({
  open,
  onClose,
  lessonId,
  correct,
  total,
  improved,
  wrong,
  onReviewComplete,
  next,
}: {
  open: boolean
  onClose: () => void
  lessonId: string
  correct: number
  total: number
  /** True only when a question answered wrong earlier is right now. */
  improved: boolean
  /** The ones that slipped, walked one at a time. Empty ⇒ no review section. */
  wrong: { ex: Exercise; prior: PriorAttempt }[]
  /** Fires once the learner reaches the end of the walk — this IS the review act. */
  onReviewComplete: () => void
  next: FinishNextStep
}) {
  // Which wrong answer we are on; null once the walk is done (or if there were none).
  const [cursor, setCursor] = useState<number | null>(wrong.length > 0 ? 0 : null)
  // The list is read once at mount, so if it arrives late the walk would never
  // start — a learner who just answered wrong would be told "that part is behind
  // us" with nothing to review. The workspace now awaits both reads before
  // opening, making that unlikely; this keeps it impossible. Only STARTS a walk,
  // never restarts one the learner already finished. (Review, 2026-08-01.)
  const walkedRef = useRef(false)
  useEffect(() => {
    if (cursor !== null) { walkedRef.current = true; return }
    if (!walkedRef.current && wrong.length > 0) setCursor(0)
  }, [wrong.length, cursor])
  // Bounded by the CURRENT list, not just by its emptiness: a shrinking list would
  // otherwise leave the footer offering "next" while the body had already dropped to
  // the breath — one beat claiming two different things. (Review, 2026-08-01.)
  const reviewing = cursor !== null && cursor < wrong.length

  // The breath (owner ruling): the next step appears only after the moment has
  // landed — and only once there is nothing left to review.
  const [showNext, setShowNext] = useState(false)
  useEffect(() => {
    if (!open || reviewing) return
    const t = setTimeout(() => setShowNext(true), FINISH.breathMs)
    return () => clearTimeout(t)
  }, [open, reviewing])

  const advance = () => {
    if (cursor === null) return
    if (cursor + 1 < wrong.length) {
      setCursor(cursor + 1)
      return
    }
    setCursor(null)          // walk finished…
    onReviewComplete()       // …and finishing it is the act itself.
  }

  const current = reviewing ? wrong[cursor!] : null

  return (
    <FocusLayer
      open={open}
      onClose={onClose}
      label="Quiz complete"
      // Deliberately generic: naming the dismiss control after a next step made
      // it indistinguishable from the CTA (it even satisfied a test written for
      // the CTA). The X closes; the footer decides where you go.
      closeLabel="Close"
      header={
        <>
          {/* Evidence first, plainly. No grade, no percentage, no celebration. */}
          <p className="text-2xl font-bold text-on-surface tabular-nums">
            {FINISH.result(correct, total)}
          </p>
          {/* Warmth only when something demonstrably moved. Otherwise: silence —
              a manufactured "you understand it now" would be a claim we can't back. */}
          {improved && (
            <p className="mt-1.5 flex items-start gap-1.5 text-sm text-on-surface">
              <LucyFace size="xs" className="mt-0.5" />
              <span>{finishImprovedLine(lessonId)}</span>
            </p>
          )}
        </>
      }
      footer={
        reviewing ? (
          <button
            type="button"
            onClick={advance}
            className="w-full min-h-11 rounded-xl bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors"
          >
            {cursor! + 1 < wrong.length ? FINISH.reviewNext : FINISH.reviewLast}
          </button>
        ) : showNext ? (
          <button
            type="button"
            onClick={next.onGo}
            className="w-full min-h-11 rounded-xl bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors animate-fade"
          >
            {next.label}
          </button>
        ) : null
      }
    >
      {reviewing && current ? (
        <div className="space-y-3 pb-2">
          <p className="flex flex-wrap items-center gap-x-2 text-xs text-on-surface-variant">
            <span className="font-semibold text-primary/80">
              {FINISH.reviewLead(wrong.length)}
            </span>
            <span className="tabular-nums">
              {FINISH.reviewProgress(cursor! + 1, wrong.length)}
            </span>
          </p>

          {/* Owner ruling: this is LEARNING, not a result screen. The explanation
              is the hero; the verdict is context. So the order is
              question → the answer → WHY (prominent) → what they picked (quiet,
              last). Leading with "you got it wrong" would make the beat about
              the mistake instead of the idea. */}
          <QuestionText className="text-on-surface-variant text-sm">{current.ex.question}</QuestionText>

          <p className="text-on-surface font-semibold"><OptionText>{current.ex.answer ?? ""}</OptionText></p>

          {current.ex.solution && (
            <div className="text-[15px] leading-relaxed text-on-surface">
              <Markdown>{current.ex.solution}</Markdown>
            </div>
          )}

          <p className="text-xs text-on-surface-variant/70 border-t border-[#3a4a40]/20 pt-2">
            {FINISH.reviewYourAnswer}: {current.prior.answer || "—"}
          </p>

          {/* The 7-step correction that already exists, one tap away. `Link` so the
              handoff is a navigation, not a page reload of an app they never left;
              `prefetch={false}` because most learners take the CTA instead, and this
              overlay should not pull the chat route down speculatively. */}
          <Link
            href={`/chat?lesson_id=${lessonId}&exercise_attempt_id=${current.prior.attempt_id}&from=practice`}
            prefetch={false}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary/90 hover:text-primary transition-colors"
          >
            <LucyFace size="xs" /> Ask Lucy about this
          </Link>
        </div>
      ) : (
        // Nothing left to review: the moment is allowed to just land.
        <p className="py-2 text-sm text-on-surface">{finishBreathLine(lessonId)}</p>
      )}
    </FocusLayer>
  )
}
