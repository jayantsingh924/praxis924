/*
 * Praxis924 — the FOCUS LAYER: the app asking for full attention, over the page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * WHY THIS EXISTS: the Checkpoint Overlay (2C) established a rhythm — dim + blur
 * the page, hold one thing, return the learner to the exact same pixel. The
 * Finish moment (2D) is the same rhythm for a different beat. Two hand-rolled
 * copies of these mechanics is precisely how this codebase shipped the same
 * overlay layout bug ~17 times (CLAUDE.md), so the mechanics live here once.
 *
 * NOT `<Modal>`: a modal reads as an interruption of the page. A focus layer
 * reads as a place you stepped into — the page stays visible behind it, which is
 * an owner ruling, not a style choice (a 100vh opaque sheet was rejected).
 *
 * Correct-by-construction, and each line is load-bearing:
 *   portal to <body>   → a fixed overlay is positioned against the nearest
 *                        ancestor with transform/filter/backdrop-filter, NOT the
 *                        viewport; triggers live inside such ancestors here.
 *   scroll lock + pad  → hiding the scrollbar widens the viewport and shifts the
 *                        page underneath. Padding the body by exactly the bar's
 *                        width is what makes "scroll position is sacred" true.
 *                        Position is never changed, so scrollY is untouched.
 *   max-h + min-h-0    → a tall body (or an open mobile keyboard) must never push
 *                        the footer below the fold.
 */
"use client"

import { useEffect, useState, ReactNode } from "react"
import { createPortal } from "react-dom"
import { X } from "lucide-react"

export function FocusLayer({
  open,
  onClose,
  label,
  header,
  footer,
  closeLabel = "Close",
  children,
}: {
  open: boolean
  onClose: () => void
  /** Accessible name for the dialog. */
  label: string
  /** Rendered above the body — the framing beat. */
  header?: ReactNode
  /** Pinned, always reachable. */
  footer?: ReactNode
  closeLabel?: string
  children: ReactNode
}) {
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose()
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [open, onClose])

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
      aria-label={label}
      className="fixed inset-0 z-[70] flex items-center justify-center p-4 sm:p-6 animate-fade"
    >
      {/* The page stays readable underneath — a focus layer, never a takeover. */}
      <div
        className="absolute inset-0 bg-[#0a100d]/75 backdrop-blur-sm"
        onClick={onClose}
        aria-hidden="true"
      />

      <div className="relative w-full max-w-2xl max-h-[90dvh] flex flex-col rounded-2xl border border-[#3a4a40]/40 bg-[#0f1714] shadow-2xl">
        <div className="shrink-0 flex items-start justify-between gap-3 px-5 pt-5 pb-3">
          <div className="min-w-0">{header}</div>
          <button
            onClick={onClose}
            aria-label={closeLabel}
            className="shrink-0 p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 min-h-0 overflow-y-auto px-5 pb-1">{children}</div>

        {footer && <div className="shrink-0 px-5 py-4">{footer}</div>}
      </div>
    </div>,
    document.body,
  )
}
