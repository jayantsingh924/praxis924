/*
 * Praxis924 — admin: preview an AI-proposed lesson order before applying it.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { X, Wand2, ArrowRight, Check, Loader2 } from "lucide-react"
import { ContentSummary } from "../../../../../services/admin-service"

export function ArrangePreviewModal({
  open,
  order,
  rationale,
  itemsById,
  onApply,
  onClose,
}: {
  open: boolean
  order: string[]
  rationale?: string | null
  itemsById: Map<string, ContentSummary>
  onApply: () => void
  onClose: () => void
}) {
  const [applying, setApplying] = useState(false)

  useEffect(() => {
    if (!open) return
    setApplying(false)
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose()
    }
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [open, onClose])

  if (!open) return null

  const handleApply = async () => {
    // Disable while the reorder request is in flight — a double-click fired
    // two concurrent PATCHes.
    if (applying) return
    setApplying(true)
    try {
      await Promise.resolve(onApply())
    } finally {
      setApplying(false)
    }
  }

  const proposed = order.map((id) => itemsById.get(id)).filter((i): i is ContentSummary => !!i)
  const current = Array.from(itemsById.values()).sort((a, b) => a.order_index - b.order_index)
  const changed = proposed.some((it, idx) => current[idx]?.id !== it.id)

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={onClose} aria-hidden />
      <div
        className="relative w-full max-w-lg max-h-[80vh] flex flex-col bg-[#0f1714] border border-primary/20 rounded-xl shadow-2xl"
        role="dialog"
        aria-modal="true"
      >
        <header className="flex items-center justify-between px-5 h-14 border-b border-[#3a4a40]/20">
          <div className="flex items-center gap-2">
            <Wand2 className="w-5 h-5 text-primary" />
            <h2 className="font-bold text-on-surface">AI-proposed order</h2>
          </div>
          <button
            onClick={onClose}
            className="h-9 w-9 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors"
            aria-label="Close"
          >
            <X className="w-5 h-5" />
          </button>
        </header>

        {/* flex-1 min-h-0 keeps a long lesson list scrolling INSIDE the modal —
            without them this child demands its full content height and pushes
            the Apply-order footer past the max-h cap (unreachable on a phone). */}
        <div className="flex-1 min-h-0 p-5 overflow-y-auto space-y-3">
          {rationale && <p className="text-sm text-on-surface-variant italic">{rationale}</p>}
          {!changed && <p className="text-sm text-emerald-300">The current order already matches the AI&apos;s recommendation.</p>}
          <ol className="space-y-1.5">
            {proposed.map((it, idx) => {
              const movedFrom = current.findIndex((c) => c.id === it.id)
              const moved = movedFrom !== idx
              return (
                <li key={it.id} className="flex items-center gap-2 text-sm bg-[#18221d] border border-[#3a4a40]/20 rounded-lg px-3 py-2">
                  <span className="text-xs font-mono text-on-surface-variant w-6 text-right tabular-nums">{idx + 1}</span>
                  <span className="text-on-surface truncate flex-1">{it.title}</span>
                  {moved && (
                    <span className="inline-flex items-center gap-1 text-[10px] text-amber-300 shrink-0">
                      #{movedFrom + 1} <ArrowRight className="w-3 h-3" /> #{idx + 1}
                    </span>
                  )}
                </li>
              )
            })}
          </ol>
        </div>

        <footer className="flex items-center justify-end gap-2 px-5 py-4 border-t border-[#3a4a40]/20">
          <button
            onClick={onClose}
            className="h-10 px-4 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors text-sm font-bold"
          >
            Cancel
          </button>
          <button
            onClick={handleApply}
            disabled={!changed || applying}
            className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container font-bold hover:bg-primary transition-all disabled:opacity-50 text-sm"
          >
            {applying ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
            {applying ? "Applying…" : "Apply order"}
          </button>
        </footer>
      </div>
    </div>
  )
}
