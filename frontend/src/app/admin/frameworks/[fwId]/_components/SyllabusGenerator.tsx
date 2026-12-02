/*
 * Praxis924 — admin: AI syllabus generator (setup-panel section).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { Wand2, Loader2, Sparkles } from "lucide-react"

const inputCls =
  "h-11 w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"

export function SyllabusGenerator({
  frameworkName,
  onGenerate,
}: {
  frameworkName?: string
  onGenerate: (payload: { subject?: string; notes?: string }) => Promise<void>
}) {
  const [subject, setSubject] = useState("")
  const [notes, setNotes] = useState("")
  const [busy, setBusy] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      await onGenerate({ subject: subject.trim() || undefined, notes: notes.trim() || undefined })
      setNotes("")
    } catch {
      /* error surfaced by the hook */
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="flex items-center gap-2">
        <Wand2 className="w-5 h-5 text-primary" />
        <h3 className="font-bold text-on-surface">Generate full syllabus</h3>
      </div>
      <p className="text-xs text-on-surface-variant">
        AI designs an ordered course (basics → advanced) and creates lesson drafts. Then use{" "}
        <strong>Generate all</strong> to fill content.
      </p>
      <input
        value={subject}
        onChange={(e) => setSubject(e.target.value)}
        placeholder={`Subject (default: ${frameworkName || "this framework"})`}
        className={inputCls}
      />
      <input
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        placeholder="Guidance / focus (optional)"
        className={inputCls}
      />
      <button
        type="submit"
        disabled={busy}
        data-testid="submit-syllabus"
        /* The action CARD that reveals this form is also labelled "Generate syllabus", so a
           name-based selector matches two elements. A testid is the stable handle. */
        className="h-11 px-5 inline-flex items-center gap-2 bg-primary-container text-on-primary-container font-bold rounded-lg hover:bg-primary transition-all disabled:opacity-60"
      >
        {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
        {busy ? "Designing syllabus…" : "Generate syllabus"}
      </button>
    </form>
  )
}
