/*
 * Praxis924 — shared centered modal overlay.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS EXISTS: same story as SidePanel — ad-hoc modals kept shipping
 * without the two responsive safeguards that matter on a phone:
 *   1. `max-h-[90vh]` + an internal-scroll body, so a tall modal (or one with
 *      the on-screen keyboard open) never pushes its action buttons off-screen.
 *   2. backdrop-click + Escape to close, and background scroll-lock.
 * Bake it once; callers pass title + body (+ optional sticky footer).
 */
"use client"

import { useEffect, useState, ReactNode } from "react"
import { createPortal } from "react-dom"
import { X } from "lucide-react"

export function Modal({
  onClose,
  title,
  icon,
  footer,
  children,
  maxWidthClass = "max-w-md",
}: {
  onClose: () => void
  title: ReactNode
  icon?: ReactNode
  footer?: ReactNode
  children: ReactNode
  maxWidthClass?: string
}) {
  // Portal to <body> — same reason as SidePanel: a transform/filter/
  // backdrop-filter ancestor would otherwise make this `fixed` overlay position
  // relative to that ancestor's box instead of the viewport.
  const [mounted, setMounted] = useState(false)
  useEffect(() => setMounted(true), [])

  // Escape to close + lock background scroll while open.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose()
    document.addEventListener("keydown", onKey)
    const prev = document.body.style.overflow
    document.body.style.overflow = "hidden"
    return () => {
      document.removeEventListener("keydown", onKey)
      document.body.style.overflow = prev
    }
  }, [onClose])

  if (!mounted) return null

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      className="fixed inset-0 z-[70] flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />
      <div
        onClick={(e) => e.stopPropagation()}
        className={`relative w-full ${maxWidthClass} max-h-[90vh] flex flex-col bg-[#18221d] border border-[#3a4a40]/30 rounded-2xl shadow-2xl overflow-hidden`}
      >
        {/* Header — shrink-0 */}
        <div className="shrink-0 flex items-center justify-between gap-3 px-5 py-4 border-b border-[#3a4a40]/20">
          <h3 className="text-sm font-bold text-on-surface flex items-center gap-2 min-w-0">
            {icon}
            <span className="truncate">{title}</span>
          </h3>
          <button
            onClick={onClose}
            aria-label="Close"
            className="shrink-0 p-1 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body — flex-1 min-h-0 overflow-y-auto (keeps footer on-screen) */}
        <div className="flex-1 min-h-0 overflow-y-auto p-5">{children}</div>

        {/* Footer — shrink-0 */}
        {footer && <div className="shrink-0 border-t border-[#3a4a40]/20 px-5 py-3">{footer}</div>}
      </div>
    </div>,
    document.body,
  )
}
