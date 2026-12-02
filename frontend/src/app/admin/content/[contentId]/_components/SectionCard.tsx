/*
 * Praxis924 — admin: one editable, collapsible lesson section.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useState } from "react"
import { ChevronDown, Pencil, Check, X, Loader2, Wand2 } from "lucide-react"
import { LessonSection, SECTION_LABELS } from "../../../../../services/admin-service"
import { Markdown } from "../../../../../components/markdown"

/** Strip a leading markdown heading that just repeats the section label
 * (the generator often emits "## Main Explanation" inside the body). */
function stripDuplicateHeading(content: string, label: string): string {
  const norm = (s: string) => s.replace(/[^a-z0-9]/gi, "").toLowerCase()
  const lines = content.replace(/^\s+/, "").split("\n")
  const m = lines[0]?.match(/^#{1,6}\s+(.*)$/)
  if (m && norm(m[1]) === norm(label)) {
    return lines.slice(1).join("\n").replace(/^\s+/, "")
  }
  return content
}

const REVISE_SUGGESTIONS = [
  "Add more code examples",
  "Simplify for beginners",
  "Make it more concise",
  "Add real-world use cases",
]

export function SectionCard({
  section,
  anchorId,
  onSave,
  onRevise,
  defaultExpanded = false,
}: {
  section: LessonSection
  anchorId: string
  onSave: (sectionId: string, content: string) => Promise<void>
  onRevise?: (sectionId: string, instruction: string) => Promise<void>
  /** Open this card's body on first render — used for Main Explanation, the section an
   *  author almost always reads first. The other three stay collapsed. */
  defaultExpanded?: boolean
}) {
  const label = SECTION_LABELS[section.section_type] || section.section_type
  // Collapsed by default (polish pass 3, points 4+5) — the parent "Sections" disclosure
  // was already collapsed, but each individual card defaulting to EXPANDED meant opening it
  // still showed all 4 full markdown bodies at once. A collapsed row now shows just the
  // label + a status dot; content, revise, and edit all wait for an explicit expand.
  const [collapsed, setCollapsed] = useState(!defaultExpanded)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(section.content || "")
  const [saving, setSaving] = useState(false)

  // AI revise (prompt-driven rewrite of this section)
  const [revising, setRevising] = useState(false)
  const [reviseOpen, setReviseOpen] = useState(false)
  const [instruction, setInstruction] = useState("")

  // Exact AI review score + rounds are demoted behind this disclosure; the header
  // shows only a colored dot as a triage cue (green strong / amber ok / red weak).
  const [aiDetailsOpen, setAiDetailsOpen] = useState(false)
  const scoreDotCls =
    section.score == null
      ? ""
      : section.score >= 7.5
        ? "bg-emerald-400"
        : section.score >= 6
          ? "bg-amber-400"
          : "bg-red-400"

  const startEdit = () => {
    setDraft(section.content || "")
    setEditing(true)
    setReviseOpen(false)
    setCollapsed(false)
  }

  const save = async () => {
    setSaving(true)
    try {
      await onSave(section.id, draft)
      setEditing(false)
    } catch {
      /* error surfaced by hook */
    } finally {
      setSaving(false)
    }
  }

  const runRevise = async (text?: string) => {
    const instr = (text ?? instruction).trim()
    if (!instr || revising || !onRevise) return
    setRevising(true)
    try {
      await onRevise(section.id, instr)
      setInstruction("")
      setReviseOpen(false)
    } catch {
      /* error surfaced by hook */
    } finally {
      setRevising(false)
    }
  }

  const hasContent = Boolean((section.content || "").trim())
  const display = stripDuplicateHeading(section.content || "", label)

  return (
    <section id={anchorId} className="scroll-mt-32 bg-[#18221d] border border-[#3a4a40]/20 rounded-xl overflow-hidden">
      <header className="px-4 py-2.5 border-b border-[#3a4a40]/20 flex items-center justify-between gap-2">
        <button onClick={() => setCollapsed((c) => !c)} className="flex items-center gap-2 text-sm font-bold text-on-surface hover:text-primary transition-colors">
          <ChevronDown className={`w-4 h-4 transition-transform ${collapsed ? "-rotate-90" : ""}`} />
          {label}
        </button>
        <div className="flex items-center gap-3">
          {section.score != null && (
            <button
              onClick={() => { setAiDetailsOpen((o) => !o); setCollapsed(false) }}
              title="AI review — click for details"
              className="flex items-center"
              aria-label={`AI review score ${section.score} of 10`}
            >
              <span className={`w-2.5 h-2.5 rounded-full ${scoreDotCls}`} />
            </button>
          )}
          {/* Revise/edit only once expanded — a collapsed row is just a label + status dot,
              not a row of icon buttons for actions on content you can't even see yet. */}
          {!collapsed && !editing && onRevise && hasContent && (
            <button
              onClick={() => { setReviseOpen((o) => !o); setCollapsed(false) }}
              className={`transition-colors ${reviseOpen ? "text-primary" : "text-on-surface-variant hover:text-primary"}`}
              title="Revise with AI (give an instruction)"
            >
              <Wand2 className="w-4 h-4" />
            </button>
          )}
          {!collapsed && !editing && (
            <button onClick={startEdit} className="text-on-surface-variant hover:text-primary transition-colors" title="Edit section">
              <Pencil className="w-4 h-4" />
            </button>
          )}
        </div>
      </header>

      {!collapsed && aiDetailsOpen && section.score != null && (
        <div className="px-4 py-2 border-b border-[#3a4a40]/20 bg-[#141c17] text-[11px] text-on-surface-variant">
          <span className="uppercase tracking-wider text-[10px] mr-2">AI Details</span>
          AI review score {section.score}/10
          {section.rounds > 0 ? ` · improved over ${section.rounds} round(s)` : " · no improvement rounds needed"}
        </div>
      )}

      {!collapsed && reviseOpen && !editing && (
        <div className="px-4 py-3 border-b border-[#3a4a40]/20 bg-[#141c17] space-y-2">
          <div className="flex items-start gap-2">
            <Wand2 className="w-4 h-4 text-primary shrink-0 mt-2.5" />
            <textarea
              value={instruction}
              onChange={(e) => setInstruction(e.target.value)}
              placeholder='Tell the AI what to change, or paste feedback from another review tool — e.g. "add a code example for async/await"'
              disabled={revising}
              rows={Math.min(12, Math.max(2, instruction.split("\n").length + 1))}
              className="flex-1 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary disabled:opacity-60 resize-y"
            />
            <div className="flex flex-col gap-2 shrink-0">
              <button
                onClick={() => runRevise()}
                disabled={revising || !instruction.trim()}
                className="h-9 px-3.5 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
              >
                {revising ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
                {revising ? "Revising…" : "Revise"}
              </button>
              <button
                onClick={() => { setReviseOpen(false); setInstruction("") }}
                disabled={revising}
                className="h-9 w-9 inline-flex items-center justify-center rounded-lg text-on-surface-variant hover:bg-[#233029] transition-colors disabled:opacity-50 self-center"
                title="Close"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5 pl-6">
            {REVISE_SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => runRevise(s)}
                disabled={revising}
                className="text-[11px] px-2 py-0.5 rounded-full border border-[#3a4a40]/30 text-on-surface-variant hover:text-primary hover:border-primary/40 transition-colors disabled:opacity-50"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {!collapsed && (
        <div className="p-4">
          {editing ? (
            <div className="space-y-3">
              <textarea
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                rows={Math.min(24, Math.max(8, draft.split("\n").length + 2))}
                className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 py-3 font-mono text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 resize-y"
              />
              <div className="flex items-center gap-2">
                <button
                  onClick={save}
                  disabled={saving}
                  className="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-60"
                >
                  {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                  {saving ? "Saving…" : "Save section"}
                </button>
                <button
                  onClick={() => setEditing(false)}
                  className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg text-on-surface-variant hover:bg-[#233029] text-sm transition-colors"
                >
                  <X className="w-4 h-4" /> Cancel
                </button>
                <span className="text-xs text-on-surface-variant ml-auto">Markdown supported</span>
              </div>
            </div>
          ) : revising ? (
            <div className="flex items-center gap-3 py-8 justify-center text-on-surface-variant text-sm">
              <Loader2 className="w-5 h-5 animate-spin text-primary" /> AI is revising this section…
            </div>
          ) : (
            <Markdown>{display || "_(empty)_"}</Markdown>
          )}
        </div>
      )}
    </section>
  )
}
