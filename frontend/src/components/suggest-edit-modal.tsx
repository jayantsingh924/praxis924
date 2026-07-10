/*
 * Praxis924 — "Suggest an edit" modal: learner reports a content issue on a section.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import { X, Lightbulb, Check } from "lucide-react"
import { engagementService, IssueReportReason } from "../services/engagement-service"

const REASONS: { value: IssueReportReason; label: string }[] = [
  { value: "incorrect", label: "Incorrect" },
  { value: "outdated", label: "Outdated" },
  { value: "unclear", label: "Unclear" },
  { value: "other", label: "Other" },
]

export function SuggestEditModal({
  lessonId, sectionId, onClose,
}: {
  lessonId: string
  sectionId?: string
  onClose: () => void
}) {
  const [reason, setReason] = useState<IssueReportReason>("incorrect")
  const [note, setNote] = useState("")
  const [submitting, setSubmitting] = useState(false)
  const [done, setDone] = useState(false)

  const submit = async () => {
    if (submitting) return
    setSubmitting(true)
    try {
      await engagementService.reportIssue(lessonId, reason, note.trim() || undefined, sectionId)
      setDone(true)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className="relative w-full max-w-sm bg-[#18221d] border border-[#3a4a40]/30 rounded-2xl p-5 shadow-2xl">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-bold text-on-surface flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-primary" /> Suggest an edit
          </h3>
          <button onClick={onClose} className="p-1 rounded-lg text-on-surface-variant hover:text-on-surface">
            <X className="w-4 h-4" />
          </button>
        </div>

        {done ? (
          <div className="py-6 text-center">
            <Check className="w-8 h-8 text-primary mx-auto mb-2" />
            <p className="text-sm text-on-surface">Thanks — an admin will review this.</p>
            <button onClick={onClose} className="mt-4 text-xs text-primary hover:underline">Close</button>
          </div>
        ) : (
          <>
            <div className="flex flex-wrap gap-2 mb-3">
              {REASONS.map((r) => (
                <button
                  key={r.value}
                  onClick={() => setReason(r.value)}
                  className={`px-2.5 py-1 rounded-lg text-xs transition-colors ${
                    reason === r.value
                      ? "bg-primary text-[#04261b] font-bold"
                      : "bg-[#0f1714] text-on-surface-variant hover:text-on-surface"
                  }`}
                >
                  {r.label}
                </button>
              ))}
            </div>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Optional details…"
              rows={3}
              className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-xl px-3 py-2 text-xs text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
            />
            <button
              onClick={submit}
              disabled={submitting}
              className="mt-3 w-full py-2 bg-primary hover:opacity-90 disabled:opacity-50 text-[#04261b] rounded-xl text-xs font-bold transition-all"
            >
              Submit
            </button>
          </>
        )}
      </div>
    </div>
  )
}
