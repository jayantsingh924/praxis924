/*
 * Praxis924 — admin: grounding citations (the source chunks a lesson was built from).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { Quote, ChevronDown } from "lucide-react"
import { Citation } from "../../../../../services/admin-service"

const METHOD_STYLES: Record<string, string> = {
  vector: "text-emerald-300 bg-emerald-500/15",
  keyword: "text-amber-300 bg-amber-500/15",
  fallback: "text-slate-300 bg-slate-500/15",
  // A trust-ranked research hit must not render in the neutral fallback style — that reads
  // as "we found nothing better" when it is the opposite.
  research: "text-violet-300 bg-violet-500/15",
}

export function CitationsPanel(
  { anchorId, citations, compact = false }:
  { anchorId: string; citations: Citation[]; compact?: boolean },
) {
  const [open, setOpen] = useState(false)
  if (citations.length === 0) return null

  return (
    <section id={anchorId} className="scroll-mt-32">
      <button
        onClick={() => setOpen((o) => !o)}
        className={`flex items-center gap-2 font-bold hover:text-primary transition-colors ${
          // Compact = rendered in the 300px sidebar, where a text-lg heading would outrank
          // the main column's own section headings and wrap.
          compact ? "text-sm text-on-surface-variant" : "text-lg text-on-surface"
        }`}
      >
        <ChevronDown className={`w-4 h-4 transition-transform ${open ? "" : "-rotate-90"}`} />
        <Quote className="w-4 h-4 text-primary" />
        Source citations ({citations.length})
      </button>
      {open && (
        <div className="mt-3 space-y-2">
          {citations.map((c) => (
            <div key={c.id} className="bg-[#18221d] border border-[#3a4a40]/20 rounded-lg p-3">
              <div className="flex items-center gap-2 flex-wrap text-xs">
                <span className="font-medium text-on-surface truncate">{c.source_name || "source"}</span>
                <span className={`uppercase tracking-wider px-1.5 py-0.5 rounded ${METHOD_STYLES[c.method] || METHOD_STYLES.fallback}`}>{c.method}</span>
                {c.score != null && <span className="text-on-surface-variant">similarity {(c.score * 100).toFixed(0)}%</span>}
              </div>
              <p className="mt-1.5 text-sm text-on-surface-variant whitespace-pre-wrap line-clamp-4">{c.snippet}</p>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
