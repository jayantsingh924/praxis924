/*
 * Praxis924 — admin: restructure the syllabus from pasted reviewer feedback.
 * Paste a critique (e.g. from another AI tool) → AI proposes a full revised
 * lesson plan (keep / rename / add / remove) → admin reviews → apply.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { X, ClipboardCheck, Loader2, Wand2, Plus, Pencil, Minus, AlertTriangle } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { RestructureProposal, RestructurePlanItem } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

const ACTION_STYLES: Record<string, { label: string; cls: string }> = {
  keep: { label: "KEEP", cls: "text-on-surface-variant bg-[#233029]" },
  rename: { label: "UPDATE", cls: "text-amber-300 bg-amber-500/10" },
  add: { label: "NEW", cls: "text-primary bg-primary/10" },
}

export function FeedbackRestructureModal({
  open,
  fwId,
  onApplied,
  onClose,
}: {
  open: boolean
  fwId: string
  onApplied: (message: string) => void
  onClose: () => void
}) {
  const [feedback, setFeedback] = useState("")
  const [proposal, setProposal] = useState<RestructureProposal | null>(null)
  const [proposing, setProposing] = useState(false)
  const [applying, setApplying] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Reset per open so a previous run's proposal never leaks into a new one.
  useEffect(() => {
    if (open) {
      setProposal(null)
      setError(null)
      setProposing(false)
      setApplying(false)
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !proposing && !applying) onClose()
    }
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [open, proposing, applying, onClose])

  if (!open) return null

  const propose = async () => {
    const fb = feedback.trim()
    if (fb.length < 20 || proposing) return
    setProposing(true)
    setError(null)
    try {
      setProposal(await adminService.proposeRestructure(fwId, fb))
    } catch (err) {
      setError(extractError(err, "Could not build a restructure plan"))
    } finally {
      setProposing(false)
    }
  }

  const apply = async () => {
    if (!proposal || applying) return
    setApplying(true)
    setError(null)
    try {
      const res = await adminService.applyRestructure(
        fwId,
        proposal.lessons.map(({ id, title, topic, level, summary }): RestructurePlanItem => ({ id, title, topic, level, summary })),
      )
      onApplied(res.message)
    } catch (err) {
      setError(extractError(err, "Could not apply the plan"))
      setApplying(false)
    }
  }

  const counts = proposal
    ? {
        add: proposal.lessons.filter((l) => l.action === "add").length,
        rename: proposal.lessons.filter((l) => l.action === "rename").length,
        keep: proposal.lessons.filter((l) => l.action === "keep").length,
      }
    : null

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" onClick={() => !proposing && !applying && onClose()} aria-hidden />
      <div className="relative w-full max-w-2xl max-h-[85vh] flex flex-col bg-[#0f1714] border border-primary/20 rounded-xl shadow-2xl">
        <header className="flex items-center justify-between px-5 py-4 border-b border-[#3a4a40]/20">
          <div className="flex items-center gap-2">
            <ClipboardCheck className="w-5 h-5 text-primary" />
            <h2 className="font-bold text-on-surface">Restructure syllabus from feedback</h2>
          </div>
          <button
            onClick={onClose}
            disabled={proposing || applying}
            className="w-8 h-8 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors disabled:opacity-50"
          >
            <X className="w-4 h-4" />
          </button>
        </header>

        <div className="flex-1 min-h-0 overflow-y-auto p-5 space-y-4">
          {!proposal ? (
            <>
              <p className="text-sm text-on-surface-variant">
                Paste a syllabus review — from ChatGPT, Claude, a colleague, anyone. The AI will apply it to this
                framework&apos;s lesson plan: renaming, merging, adding and removing lessons as recommended. You&apos;ll
                see the full plan before anything changes.
              </p>
              <textarea
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
                placeholder={'Paste the reviewer feedback here…\ne.g. "Recursion should move next to Functions; Dynamic Memory is duplicated; Stack/Queue/Hash Table are missing…"'}
                rows={12}
                disabled={proposing}
                className="w-full bg-[#18221d] border border-[#3a4a40]/30 rounded-lg px-4 py-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary resize-y disabled:opacity-60"
              />
              {feedback.trim().length > 0 && feedback.trim().length < 20 && (
                <p className="text-xs text-amber-300">Feedback is too short — paste the full critique (min 20 characters).</p>
              )}
            </>
          ) : (
            <>
              {proposal.rationale && (
                <div className="rounded-lg bg-primary/5 border border-primary/20 p-3 text-sm text-on-surface">
                  <span className="text-primary font-bold">AI plan: </span>{proposal.rationale}
                </div>
              )}
              <div className="flex items-center gap-2 text-xs text-on-surface-variant flex-wrap">
                <span className="inline-flex items-center gap-1"><Plus className="w-3.5 h-3.5 text-primary" /> {counts!.add} new</span>
                <span className="inline-flex items-center gap-1"><Pencil className="w-3.5 h-3.5 text-amber-300" /> {counts!.rename} updated</span>
                <span>· {counts!.keep} kept</span>
                <span className="inline-flex items-center gap-1"><Minus className="w-3.5 h-3.5 text-red-400" /> {proposal.removed.length} removed</span>
              </div>

              <ol className="space-y-1.5">
                {proposal.lessons.map((l, idx) => {
                  const a = ACTION_STYLES[l.action || "keep"] || ACTION_STYLES.keep
                  return (
                    <li key={`${l.id || "new"}-${idx}`} className="flex items-start gap-3 bg-[#18221d] border border-[#3a4a40]/20 rounded-lg px-3 py-2">
                      <span className="text-xs text-on-surface-variant w-6 text-right shrink-0 mt-0.5">{idx + 1}</span>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm text-on-surface">{l.title}</div>
                        {l.action === "rename" && l.old_title && (
                          <div className="text-[11px] text-on-surface-variant truncate">was: {l.old_title}</div>
                        )}
                        {l.summary && <div className="text-[11px] text-on-surface-variant/80 truncate">{l.summary}</div>}
                      </div>
                      <span className="text-[10px] text-on-surface-variant uppercase shrink-0 mt-0.5">{l.level}</span>
                      <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded shrink-0 ${a.cls}`}>{a.label}</span>
                    </li>
                  )
                })}
              </ol>

              {proposal.removed.length > 0 && (
                <div className="rounded-lg bg-red-500/5 border border-red-500/20 p-3 space-y-1.5">
                  <p className="text-xs font-bold text-red-300 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" /> These lessons will be DELETED (content + learner progress):
                  </p>
                  <ul className="text-sm text-on-surface space-y-0.5">
                    {proposal.removed.map((r) => (
                      <li key={r.id} className="flex items-center gap-2">
                        <Minus className="w-3.5 h-3.5 text-red-400 shrink-0" /> {r.title}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}

          {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}
        </div>

        <footer className="flex items-center justify-between gap-2 px-5 py-4 border-t border-[#3a4a40]/20">
          {proposal ? (
            <button
              onClick={() => setProposal(null)}
              disabled={applying}
              className="h-10 px-4 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors text-sm font-bold disabled:opacity-50"
            >
              ← Edit feedback
            </button>
          ) : <span />}
          <div className="flex items-center gap-2">
            <button
              onClick={onClose}
              disabled={proposing || applying}
              className="h-10 px-4 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-[#233029] transition-colors text-sm font-bold disabled:opacity-50"
            >
              Cancel
            </button>
            {!proposal ? (
              <button
                onClick={propose}
                disabled={proposing || feedback.trim().length < 20}
                className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container font-bold hover:bg-primary transition-all disabled:opacity-50 text-sm"
              >
                {proposing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
                {proposing ? "Building plan…" : "Propose changes"}
              </button>
            ) : (
              <button
                onClick={apply}
                disabled={applying}
                className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container font-bold hover:bg-primary transition-all disabled:opacity-50 text-sm"
              >
                {applying ? <Loader2 className="w-4 h-4 animate-spin" /> : <ClipboardCheck className="w-4 h-4" />}
                {applying ? "Applying…" : `Apply plan (${proposal.lessons.length} lessons)`}
              </button>
            )}
          </div>
        </footer>
      </div>
    </div>
  )
}
