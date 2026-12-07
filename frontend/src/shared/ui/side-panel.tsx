/*
 * Praxis924 — shared right-side sliding drawer.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS EXISTS: every feature that needs a side drawer (notes, discussion,
 * etc.) used to hand-roll the same flex skeleton, and each one independently
 * forgot the same responsive fixes — most importantly `min-h-0` on the scroll
 * body (without it the body demands its full content height, overflowing the
 * `h-screen` panel and pushing a sticky footer off the bottom of the screen).
 * Bake the correct skeleton once here; features supply header/body/footer only.
 *
 * Skeleton guaranteed correct-by-construction:
 *   panel  → flex flex-col h-[100dvh]      (fills the *visible* viewport; 100vh
 *                                          overshoots on mobile — the browser
 *                                          chrome pushes the footer off-screen)
 *   header → shrink-0                       (never scrolls, never shrinks)
 *   body   → flex-1 min-h-0 overflow-y-auto (scrolls internally, the fix)
 *   footer → shrink-0                       (always reachable, pinned bottom)
 */
"use client"

import { useEffect, useState, ReactNode } from "react"
import { createPortal } from "react-dom"
import { X } from "lucide-react"

export function SidePanel({
  open,
  onClose,
  title,
  subtitle,
  footer,
  children,
  widthClass = "sm:w-96",
}: {
  open: boolean
  onClose: () => void
  title: string
  subtitle?: string
  footer?: ReactNode
  children: ReactNode
  widthClass?: string
}) {
  // Portal to <body>: a `position:fixed` panel is positioned relative to the
  // nearest ancestor with a transform/filter/backdrop-filter (which establish a
  // containing block for fixed descendants), NOT the viewport. This panel's
  // trigger often lives inside a `backdrop-blur` sticky bar, which would pin the
  // panel to that bar's box and make it peek from a corner. Rendering into
  // <body> guarantees it's always viewport-relative. `mounted` guards SSR.
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])

  // Close on Escape while open.
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose()
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [open, onClose])

  // Lock background scroll while open — but only on mobile, where the panel is
  // a full-screen sheet. On desktop the drawer sits beside its own column and
  // the user still needs to scroll the page behind it, so leave scroll alone.
  useEffect(() => {
    if (!open) return
    if (!window.matchMedia("(max-width: 639px)").matches) return
    const prev = document.body.style.overflow
    document.body.style.overflow = "hidden"
    return () => { document.body.style.overflow = prev }
  }, [open])

  if (!mounted) return null

  return createPortal(
    <>
      {/* Backdrop — mobile only; on desktop the drawer sits over its own column. */}
      {open && <div className="fixed inset-0 z-[60] bg-black/40 sm:hidden" onClick={onClose} />}

      <div
        role="dialog"
        aria-modal="true"
        aria-hidden={!open}
        className={`fixed top-0 right-0 z-[61] h-[100dvh] w-full ${widthClass} bg-[#0f1714] border-l border-[#3a4a40]/20 shadow-2xl flex flex-col transition-transform duration-300 ${
          open ? "translate-x-0" : "translate-x-full"
        }`}
      >
        {/* Header — shrink-0 */}
        <div className="relative shrink-0 px-4 py-4 bg-gradient-to-b from-[#131c17] to-[#0a100d] border-b border-[#3a4a40]/20 overflow-hidden">
          <div className="absolute -top-10 -right-10 w-32 h-32 rounded-full bg-primary/10 blur-3xl pointer-events-none" />
          <div className="relative flex items-center justify-between">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="h-5 w-1 rounded-full bg-gradient-to-b from-primary to-[#10c98c] shrink-0" />
              <div className="min-w-0">
                <h4 className="text-sm font-bold text-on-surface leading-tight truncate">{title}</h4>
                {subtitle && (
                  <p className="text-[10px] text-on-surface-variant/70 font-mono uppercase tracking-wider mt-0.5 truncate">
                    {subtitle}
                  </p>
                )}
              </div>
            </div>
            <button
              onClick={onClose}
              aria-label="Close"
              className="shrink-0 p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Body — flex-1 min-h-0 overflow-y-auto (the load-bearing part) */}
        <div className="flex-1 min-h-0 overflow-y-auto">{children}</div>

        {/* Footer — shrink-0, always reachable */}
        {footer && <div className="shrink-0 border-t border-[#3a4a40]/15 bg-[#0a100d]">{footer}</div>}
      </div>
    </>,
    document.body,
  )
}
