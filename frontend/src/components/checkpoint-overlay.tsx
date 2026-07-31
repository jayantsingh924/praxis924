/*
 * Praxis924 — the Checkpoint Overlay: a FOCUS LAYER over the lesson.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Step 2C (design: docs/plans/checkpoint-overlay-design.md, owner-approved with
 * rulings 2026-07-31). It exists to give every lesson the same rhythm:
 *
 *     reading … → Lucy: "let's check this" → FOCUS LAYER → answer → back to the
 *     exact same paragraph
 *
 * OWNER RULINGS BAKED IN (do not "simplify" these away):
 *  1. FOCUS LAYER, not a takeover. The lesson stays visible behind a dim + blur,
 *     so the learner feels *inside* the lesson, not moved to another screen.
 *     A 100vh opaque sheet was explicitly rejected.
 *  2. SCROLL POSITION IS SACRED. This is a portal over a lesson that never
 *     unmounts — no route, no remount, no re-fetch. Scroll-lock compensates for
 *     the scrollbar's width, because hiding it without compensation shifts the
 *     page underneath: the exact "flash" the ruling forbids.
 *  3. LUCY IS THE MENTOR, NOT THE EXAMINER. She frames the moment ("let's check
 *     this before we move on"); the SYSTEM owns the question. Her voice never
 *     appears inside the question itself.
 *  4. SKIPPABLE, and skipping is a non-event: closing records nothing and
 *     advances nothing. "Unanswered" is already derivable from attempts, so the
 *     skip needs no stored fact (state machine D2 — derive, never store).
 *  5. A quiet "Quick Check · 1 of 2" bounds the ask before the learner enters.
 *
 * Adds no state, no fact, no endpoint — the answer inside is the same
 * ExerciseItem writing the same evidence it always did.
 */
"use client"

import { useEffect, useState, ReactNode } from "react"
import { createPortal } from "react-dom"
import { X } from "lucide-react"

import { LucyMark } from "./lucy-mark"
import { CHECKPOINT } from "../lib/lucy-voice"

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
  // Portal to <body>: a fixed overlay is positioned against the nearest ancestor
  // with a transform/filter/backdrop-filter, not the viewport — and this one's
  // trigger sits inside lesson content that may have either.
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose()
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [open, onClose])

  // Scroll lock WITHOUT a visual jump (ruling 2): removing the scrollbar widens
  // the viewport and shifts every centred element left. Pad the body by exactly
  // the scrollbar's width for as long as we hide it. Position is never changed,
  // so scrollY is untouched and closing returns to the same pixel.
  useEffect(() => {
    if (!open) return
    const barWidth = window.innerWidth - document.documentElement.clientWidth
    const prevOverflow = document.body.style.overflow
    const prevPadding = document.body.style.paddingRight
    document.body.style.overflow = "hidden"
    if (barWidth > 0) document.body.style.paddingRight = `${barWidth}px`
    return () => {
      document.body.style.overflow = prevOverflow
      document.body.style.paddingRight = prevPadding
    }
  }, [open])

  if (!mounted || !open) return null

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-label={CHECKPOINT.label(index, total)}
      className="fixed inset-0 z-[70] flex items-center justify-center p-4 sm:p-6 animate-fade"
    >
      {/* The focus layer itself — the lesson stays readable underneath. */}
      <div
        className="absolute inset-0 bg-[#0a100d]/75 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* max-h + internal scroll: a tall question (or an open mobile keyboard)
          must never push the dismiss control below the fold. */}
      <div className="relative w-full max-w-2xl max-h-[90dvh] flex flex-col rounded-2xl border border-[#3a4a40]/40 bg-[#0f1714] shadow-2xl">
        <div className="shrink-0 flex items-start justify-between gap-3 px-5 pt-5 pb-3">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-widest text-primary/80">
              {CHECKPOINT.label(index, total)}
            </p>
            {/* Lucy frames the moment; she never asks the question (ruling 3). */}
            <p className="mt-1.5 flex items-start gap-1.5 text-sm text-on-surface">
              <LucyMark size={16} className="shrink-0 mt-0.5" />
              <span>{CHECKPOINT.lead}</span>
            </p>
          </div>
          <button
            onClick={onClose}
            aria-label={CHECKPOINT.close}
            className="shrink-0 p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto px-5 pb-1">{children}</div>

        <div className="shrink-0 px-5 py-4">
          <button
            onClick={onClose}
            className="w-full min-h-11 rounded-xl border border-[#3a4a40]/30 text-sm font-semibold text-on-surface-variant hover:border-primary/40 hover:text-primary transition-colors"
          >
            {answered ? CHECKPOINT.closeAnswered : CHECKPOINT.close}
          </button>
        </div>
      </div>
    </div>,
    document.body,
  )
}
