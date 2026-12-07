/*
 * Praxis924 — the Checkpoint Overlay: a FOCUS LAYER over the lesson.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Step 2C (design: docs/plans/checkpoint-overlay-design.md, owner-approved with
 * rulings; FROZEN 2026-07-31). It gives every lesson the same rhythm:
 *
 *     reading … → Lucy: "let's check this" → FOCUS LAYER → answer → back to the
 *     exact same paragraph
 *
 * OWNER RULINGS BAKED IN (do not "simplify" these away):
 *  1. FOCUS LAYER, not a takeover. The lesson stays visible behind a dim + blur,
 *     so the learner feels *inside* the lesson. A 100vh opaque sheet was rejected.
 *  2. SCROLL POSITION IS SACRED — no route, no remount, no jump. The mechanics
 *     that guarantee it now live in <FocusLayer> (ui/focus-layer.tsx).
 *  3. LUCY IS THE MENTOR, NOT THE EXAMINER. She frames the moment; the SYSTEM
 *     owns the question. Her voice never appears inside the question itself.
 *  4. SKIPPABLE, and skipping is a non-event: closing records nothing and
 *     advances nothing ("unanswered" is already derivable from attempts, so the
 *     skip needs no stored fact — state machine D2).
 *  5. A quiet "Quick Check · 1 of 2" bounds the ask before the learner enters.
 *
 * Adds no state, no fact, no endpoint — the answer inside is the same
 * ExerciseItem writing the same evidence it always did.
 *
 * NOTE ON THE FREEZE: the overlay mechanics were extracted verbatim into
 * <FocusLayer> when the Finish moment (2D) needed the identical rhythm — a
 * behaviour-preserving move, not a change to this experience. Duplicating them
 * instead is the documented cause of a layout bug this codebase shipped
 * repeatedly (CLAUDE.md overlay rules).
 */
"use client"

import { ReactNode } from "react"

import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { FocusLayer } from "@/shared/ui/focus-layer"
import { CHECKPOINT } from "@/domains/mentor/lib/lucy-voice"

export function CheckpointOverlay({
  open,
  onClose,
  index,
  total,
  answered,
  children,
}: {
  open: boolean
  onClose: () => void
  /** 1-based position, for the "1 of 2" label. */
  index: number
  total: number
  /** Switches the dismiss control's wording once evidence exists. */
  answered: boolean
  children: ReactNode
}) {
  return (
    <FocusLayer
      open={open}
      onClose={onClose}
      label={CHECKPOINT.label(index, total)}
      closeLabel={CHECKPOINT.close}
      header={
        <>
          <p className="text-[10px] font-bold uppercase tracking-widest text-primary/80">
            {CHECKPOINT.label(index, total)}
          </p>
          {/* Lucy frames the moment; she never asks the question (ruling 3). */}
          <p className="mt-1.5 flex items-start gap-1.5 text-sm text-on-surface">
            <LucyFace size="xs" className="mt-0.5" />
            <span>{CHECKPOINT.lead}</span>
          </p>
        </>
      }
      footer={
        <button
          type="button"
          onClick={onClose}
          className="w-full min-h-11 rounded-xl border border-[#3a4a40]/30 text-sm font-semibold text-on-surface-variant hover:border-primary/40 hover:text-primary transition-colors"
        >
          {answered ? CHECKPOINT.closeAnswered : CHECKPOINT.close}
        </button>
      }
    >
      {children}
    </FocusLayer>
  )
}
