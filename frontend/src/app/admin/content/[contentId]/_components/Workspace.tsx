/*
 * Praxis924 — admin: the AI draft card + separate version history for one lesson.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * AI proposes, authors publish. A published lesson's generation lands here as a DRAFT;
 * learners keep reading the live version until an author publishes it. History is the
 * other half: every overwrite snapshots first, so nothing an author wrote is ever lost.
 *
 * Redesigned 2026-08-16 (second pass): there used to be ONE "Workspace" accordion with a
 * drafts/history TAB SWITCHER, and the drafts tab then rendered ANOTHER nested list with its
 * own "AI draft" chip and its own Publish button — "AI Draft -> Drafts (1) -> AI draft ->
 * Publish draft" was a real, confusing four-level nest. There is at most ONE open draft per
 * lesson (backend: `get_open_draft`), so it does not need a list, a tab, or an accordion at
 * all — it needs ONE flat card with everything on it. History is now a fully separate,
 * independently-collapsed section below, never sharing a toggle or a tab with the draft.
 *
 * Two deliberate UX rules from the owner (2026-08-06), still honored:
 *  - Speak like an author, not a database. "AI draft · 2 min ago · Not published",
 *    never "v5 · 11,058 chars".
 *  - Compare is the primary way to judge a draft — an author asks "what changed?",
 *    not "show me the markdown".
 */
"use client"

import { useEffect, useState } from "react"
import {
  History, RotateCcw, ChevronDown, ChevronRight, Loader2, GitCompare, Send, Trash2, Eye,
  BrainCircuit,
} from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { LessonRevision, LessonRevisionDetail, LessonSection } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

const REASON_LABEL: Record<string, string> = {
  ai_draft: "AI draft", regenerate: "Replaced by AI", fill_gaps: "Gaps filled by AI",
  revise_section: "Revised by AI", manual_edit: "Your edit", restore: "Restored",
  sync_pull: "Synced from library",
}

function when(iso?: string | null): string {
  if (!iso) return ""
  const m = Math.round((Date.now() - new Date(iso).getTime()) / 60000)
  if (m < 1) return "just now"
  if (m < 60) return `${m} min ago`
  const h = Math.round(m / 60)
  if (h < 24) return `${h} hours ago`
  if (h < 48) return "yesterday"
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" })
}

function ageBucket(iso?: string | null): string {
  if (!iso) return "Earlier"
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000)
  if (days <= 0) return "Today"
  if (days === 1) return "Yesterday"
  if (days <= 7) return "This week"
  return "Earlier"
}

const SECTION_LABEL: Record<string, string> = {
  main_explanation: "Main explanation", practical_explanation: "Practical",
  key_principles: "Key principles", summary: "Summary",
}

type DiffLine = { kind: "same" | "add" | "del"; text: string }

/** Line diff via a longest-common-subsequence table. Sections are a few hundred lines at
 * most, so the quadratic table is fine and beats pulling in a diff dependency. */
function diffLines(before: string, after: string): DiffLine[] {
  const a = before.split("\n")
  const b = after.split("\n")
  const n = a.length
  const m = b.length
  const lcs: number[][] = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0))
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      lcs[i][j] = a[i] === b[j] ? lcs[i + 1][j + 1] + 1 : Math.max(lcs[i + 1][j], lcs[i][j + 1])
    }
  }
  const out: DiffLine[] = []
  let i = 0
  let j = 0
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      out.push({ kind: "same", text: a[i] })
      i++
      j++
    } else if (lcs[i + 1][j] >= lcs[i][j + 1]) {
      out.push({ kind: "del", text: a[i++] })
    } else {
      out.push({ kind: "add", text: b[j++] })
    }
  }
  while (i < n) out.push({ kind: "del", text: a[i++] })
  while (j < m) out.push({ kind: "add", text: b[j++] })
  return out
}

function withContext(lines: DiffLine[], context = 2): (DiffLine | { kind: "gap"; text: string })[] {
  const keep = new Set<number>()
  lines.forEach((l, idx) => {
    if (l.kind === "same") return
    for (let k = idx - context; k <= idx + context; k++) if (k >= 0 && k < lines.length) keep.add(k)
  })
  const out: (DiffLine | { kind: "gap"; text: string })[] = []
  let skipped = 0
  lines.forEach((l, idx) => {
    if (keep.has(idx)) {
      if (skipped > 0) {
        out.push({ kind: "gap", text: `${skipped} unchanged line${skipped === 1 ? "" : "s"}` })
        skipped = 0
      }
      out.push(l)
    } else {
      skipped++
    }
  })
  if (skipped > 0) out.push({ kind: "gap", text: `${skipped} unchanged line${skipped === 1 ? "" : "s"}` })
  return out
}

/** Which sections a revision changes, in one line — an author needs "what moved?" before
 * "show me every line". Returns the section labels only (no leading "Changes:" prose); the
 * caller decides how to present it. */
function changedSections(live: LessonSection[], rev: LessonRevisionDetail): string[] {
  const liveByType = new Map(live.map((s) => [String(s.section_type), s.content || ""]))
  const changed: string[] = []
  for (const s of rev.sections || []) {
    const before = liveByType.get(s.section_type)
    if (before === undefined) changed.push(`${SECTION_LABEL[s.section_type] ?? s.section_type} (new)`)
    else if (before !== (s.content || "")) changed.push(SECTION_LABEL[s.section_type] ?? s.section_type)
  }
  return changed
}

function CompareView({ live, revision }: { live: LessonSection[]; revision: LessonRevisionDetail }) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set())
  const liveByType = new Map(live.map((s) => [String(s.section_type), s.content || ""]))
  const revByType = new Map((revision.sections || []).map((s) => [s.section_type, s.content || ""]))
  const types = Array.from(
    new Set(Array.from(liveByType.keys()).concat(Array.from(revByType.keys()))),
  )

  return (
    <div className="space-y-3">
      {types.map((t) => {
        const before = liveByType.get(t) ?? ""
        const after = revByType.get(t) ?? ""
        if (before === after) {
          return (
            <div key={t} className="flex items-center gap-2 text-[12px] text-on-surface-variant">
              <span className="w-1.5 h-1.5 rounded-full bg-[#3a4a40]" />
              {SECTION_LABEL[t] ?? t} — unchanged
            </div>
          )
        }
        const rows = withContext(diffLines(before, after))
        const added = rows.filter((r) => r.kind === "add").length
        const removed = rows.filter((r) => r.kind === "del").length
        const showLines = expanded.has(t)
        return (
          <div key={t} className="rounded-lg border border-[#3a4a40]/30 overflow-hidden">
            <div className="flex items-center gap-2 px-3 py-2 bg-[#152019] text-[12px]">
              <span className="font-semibold text-on-surface">{SECTION_LABEL[t] ?? t}</span>
              <span className="text-amber-300">
                {!before ? "new section" : !after ? "removed" : "changed"}
              </span>
              <button
                onClick={() =>
                  setExpanded((prev) => {
                    const n = new Set(prev)
                    n.has(t) ? n.delete(t) : n.add(t)
                    return n
                  })
                }
                className="ml-auto inline-flex items-center gap-1 text-[11px] text-on-surface-variant hover:text-on-surface transition-colors"
              >
                {showLines ? "Hide lines" : "See changes"}
                <span className="font-mono">
                  <span className="text-emerald-300">+{added}</span>{" "}
                  <span className="text-red-300">−{removed}</span>
                </span>
              </button>
            </div>
            {showLines && (
            <div className="max-h-[280px] overflow-y-auto bg-[#0b120f] font-mono text-[11px] leading-5">
              {rows.map((r, i) =>
                r.kind === "gap" ? (
                  <div key={i} className="px-3 py-0.5 text-on-surface-variant/40 italic">
                    ⋯ {r.text}
                  </div>
                ) : (
                  <div
                    key={i}
                    className={`px-3 whitespace-pre-wrap break-words ${
                      r.kind === "add"
                        ? "bg-emerald-500/10 text-emerald-200"
                        : r.kind === "del"
                          ? "bg-red-500/10 text-red-200"
                          : "text-on-surface-variant/70"
                    }`}
                  >
                    <span className="select-none opacity-50">
                      {r.kind === "add" ? "+ " : r.kind === "del" ? "− " : "  "}
                    </span>
                    {r.text || " "}
                  </div>
                ),
              )}
            </div>
            )}
          </div>
        )
      })}
    </div>
  )
}

export function Workspace({
  contentId, liveSections, onChanged, lessonPublished,
  draftRevisionId, draftCitationCount = 0, draftResearchCitationCount = 0,
}: {
  contentId: string
  liveSections: LessonSection[]
  onChanged: () => void
  /** Whether the lesson is currently live — a draft only ever exists on a published lesson,
   *  so an unpublished one shows nothing here at all rather than a confusing "No draft". */
  lessonPublished: boolean
  draftRevisionId?: string | null
  draftCitationCount?: number
  draftResearchCitationCount?: number
}) {
  const hasDraft = !!draftRevisionId
  const researchGrounded = draftResearchCitationCount > 0

  const [draftDetail, setDraftDetail] = useState<LessonRevisionDetail | null>(null)
  const [compareOpen, setCompareOpen] = useState(false)
  const [busyDraft, setBusyDraft] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Fetched eagerly the moment a draft id is known — NOT gated behind an expand click,
  // because "Generated N min ago" and "Changes: ..." are exactly what point 2 asks the card
  // to show up front, not behind a second click.
  useEffect(() => {
    if (!draftRevisionId) {
      setDraftDetail(null)
      setCompareOpen(false)
      return
    }
    let active = true
    adminService
      .getLessonRevision(contentId, draftRevisionId)
      .then((d) => { if (active) setDraftDetail(d) })
      .catch(() => { if (active) setDraftDetail(null) })
    return () => { active = false }
  }, [contentId, draftRevisionId])

  const publish = async () => {
    if (!draftRevisionId) return
    setBusyDraft(true); setError(null)
    try {
      await adminService.publishLessonDraft(contentId, draftRevisionId)
      onChanged()
    } catch (e) {
      setError(extractError(e, "Could not publish this draft"))
    } finally {
      setBusyDraft(false)
    }
  }

  const discard = async () => {
    if (!draftRevisionId) return
    // The only destructive action here — a draft, once discarded, is gone (it was never
    // live, so history has nothing to restore it from).
    if (!confirm("Discard this AI draft? Learners never saw it, and it cannot be brought back.")) return
    setBusyDraft(true); setError(null)
    try {
      await adminService.discardLessonDraft(contentId, draftRevisionId)
      onChanged()
    } catch (e) {
      setError(extractError(e, "Could not discard this draft"))
    } finally {
      setBusyDraft(false)
    }
  }

  const changes = draftDetail ? changedSections(liveSections, draftDetail) : []

  return (
    <div className="space-y-3">
      {/* ---- The ONE draft card. No tabs, no nested list — there is at most one open
           draft per lesson, so it never needed one. Renders nothing at all for a lesson
           that has never been published (drafts aren't a concept there yet). ---- */}
      {hasDraft ? (
        <section className="rounded-xl border border-primary/30 bg-primary/[0.05] p-3 sm:p-4">
          <div className="flex items-center gap-2 flex-wrap">
            <h2 className="font-bold text-on-surface">AI Draft</h2>
            <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-amber-500/15 text-amber-300">
              Not published
            </span>
            {researchGrounded && (
              <span title="Carries research citations" className="inline-flex">
                <BrainCircuit className="w-3.5 h-3.5 text-violet-300" />
              </span>
            )}
            <span className="ml-auto text-[12px] text-on-surface-variant">
              {draftDetail ? `Generated ${when(draftDetail.created_at)}` : ""}
            </span>
          </div>

          <p className="mt-1.5 text-[12px] text-on-surface-variant">
            {draftCitationCount > 0
              ? `${draftCitationCount} citation${draftCitationCount === 1 ? "" : "s"}${researchGrounded ? " · research" : ""}`
              : "No citations"}
            {changes.length > 0 && <> · Changes: {changes.join(" · ")}</>}
          </p>

          {error && <p className="mt-1.5 text-xs text-red-300">{error}</p>}

          <div className="mt-3 flex items-center gap-2 flex-wrap">
            <a
              href={`/learn/lessons/${contentId}?preview=${draftRevisionId}`}
              target="_blank"
              rel="noopener noreferrer"
              className="h-8 px-3 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-xs font-bold hover:bg-primary transition-all"
            >
              <Eye className="w-3.5 h-3.5" /> Review Draft
            </a>
            <button
              onClick={() => setCompareOpen((v) => !v)}
              className="h-8 px-2.5 inline-flex items-center gap-1.5 rounded-lg border border-[#3a4a40]/40 text-[11px] font-semibold text-on-surface-variant hover:text-on-surface transition-colors"
            >
              <GitCompare className="w-3.5 h-3.5" /> {compareOpen ? "Hide compare" : "Compare"}
            </button>
            <button
              onClick={publish}
              disabled={busyDraft}
              className="h-8 px-2.5 inline-flex items-center gap-1.5 rounded-lg bg-primary text-on-surface text-[11px] font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50"
            >
              {busyDraft ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
              Publish
            </button>
            <button
              onClick={discard}
              disabled={busyDraft}
              className="h-8 px-2.5 inline-flex items-center gap-1.5 rounded-lg border border-[#3a4a40]/40 text-[11px] font-semibold text-on-surface-variant hover:text-red-300 transition-colors disabled:opacity-50"
            >
              <Trash2 className="w-3.5 h-3.5" /> Discard
            </button>
          </div>

          {compareOpen && draftDetail && (
            <div className="mt-3 pt-3 border-t border-[#3a4a40]/20">
              <p className="mb-2 text-[11px] text-on-surface-variant">
                <span className="text-red-300">− live</span> ·{" "}
                <span className="text-emerald-300">+ draft</span>
              </p>
              <CompareView live={liveSections} revision={draftDetail} />
            </div>
          )}
        </section>
      ) : lessonPublished ? (
        // No large empty card for "nothing to review" (design point 9) — one quiet line.
        <p className="text-[12px] text-on-surface-variant">No draft — learners see the current version.</p>
      ) : null}

      <VersionHistory contentId={contentId} liveSections={liveSections} onChanged={onChanged} />
    </div>
  )
}

/** Fully separate from the draft card above — its own toggle, its own (lazy) fetch. Never
 * shares a tab or an accordion with the draft, which is exactly what made the old UI read as
 * "AI Draft -> Drafts (1) -> AI draft -> Publish draft". */
function VersionHistory({
  contentId, liveSections, onChanged,
}: {
  contentId: string
  liveSections: LessonSection[]
  onChanged: () => void
}) {
  const [open, setOpen] = useState(false)
  const [rows, setRows] = useState<LessonRevision[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [compare, setCompare] = useState<LessonRevisionDetail | null>(null)

  useEffect(() => {
    if (!open || rows.length > 0) return
    setLoading(true)
    adminService
      .listLessonRevisions(contentId)
      .then((data) => setRows(data.filter((r) => !r.is_draft)))
      .catch((e) => setError(extractError(e, "Could not load history")))
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  const showCompare = async (id: string) => {
    if (compare?.id === id) { setCompare(null); return }
    setBusyId(id)
    try {
      setCompare(await adminService.getLessonRevision(contentId, id))
    } catch (e) {
      setError(extractError(e, "Could not load that version"))
    } finally {
      setBusyId(null)
    }
  }

  const restore = async (id: string) => {
    setBusyId(id)
    try {
      await adminService.restoreLessonRevision(contentId, id)
      setCompare(null)
      onChanged()
    } catch (e) {
      setError(extractError(e, "That action did not go through"))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="rounded-xl border border-[#3a4a40]/20 bg-surface">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-2 px-3 py-2.5 text-left group"
        aria-expanded={open}
      >
        {open ? (
          <ChevronDown className="w-4 h-4 text-on-surface-variant shrink-0" />
        ) : (
          <ChevronRight className="w-4 h-4 text-on-surface-variant shrink-0" />
        )}
        <History className="w-3.5 h-3.5 text-on-surface-variant shrink-0" />
        <span className="text-sm font-semibold text-on-surface-variant group-hover:text-on-surface transition-colors">
          Version history{rows.length > 0 ? ` (${rows.length})` : ""}
        </span>
      </button>

      {open && (
        <div className="border-t border-[#3a4a40]/20 px-3 py-2.5">
          {error && <p className="text-xs text-red-300 mb-2">{error}</p>}
          {loading ? (
            <p className="text-sm text-on-surface-variant">Loading…</p>
          ) : rows.length === 0 ? (
            <p className="text-sm text-on-surface-variant">
              No earlier versions yet — every AI action saves one first.
            </p>
          ) : (
            <div className="space-y-3 max-h-[340px] overflow-y-auto">
              {["Today", "Yesterday", "This week", "Earlier"].map((bucket) => {
                const inBucket = rows.filter((r) => ageBucket(r.created_at) === bucket)
                if (inBucket.length === 0) return null
                return (
                  <div key={bucket}>
                    <p className="mb-1 text-[10px] uppercase tracking-wide text-on-surface-variant/60">{bucket}</p>
                    <ul className="space-y-1.5">
                      {inBucket.map((r) => {
                        const isCompare = compare?.id === r.id
                        return (
                          <li key={r.id} className="rounded-lg border border-[#3a4a40]/25 bg-[#0f1714]">
                            <div className="flex flex-wrap items-center gap-2 px-3 py-2">
                              <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-slate-500/15 text-slate-300">
                                {REASON_LABEL[r.reason] ?? "Changed"}
                              </span>
                              <span className="text-[12px] text-on-surface">{when(r.created_at)}</span>
                              <span className="text-[11px] text-on-surface-variant/70">
                                {r.section_count} sections · {r.exercise_count} exercises
                              </span>
                              <div className="ml-auto flex items-center gap-1.5">
                                <a
                                  href={`/learn/lessons/${contentId}?preview=${r.id}`}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-[11px] text-on-surface-variant hover:text-on-surface transition-colors"
                                  title="Open THIS version in the real learner UI"
                                >
                                  <Eye className="w-3 h-3" /> View
                                </a>
                                <button
                                  onClick={() => showCompare(r.id)}
                                  className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-[11px] text-on-surface-variant hover:text-on-surface transition-colors"
                                >
                                  {busyId === r.id && !isCompare ? (
                                    <Loader2 className="w-3 h-3 animate-spin" />
                                  ) : (
                                    <GitCompare className="w-3 h-3" />
                                  )}
                                  {isCompare ? "Hide" : "Compare"}
                                </button>
                                <button
                                  onClick={() => restore(r.id)}
                                  disabled={busyId === r.id}
                                  className="h-7 px-2 inline-flex items-center gap-1 rounded-md bg-primary/15 text-primary text-[11px] font-semibold hover:bg-primary/25 transition-colors disabled:opacity-50"
                                >
                                  <RotateCcw className="w-3 h-3" /> Restore
                                </button>
                              </div>
                            </div>
                            {isCompare && compare && (
                              <div className="border-t border-[#3a4a40]/20 px-3 py-2">
                                <p className="mb-2 text-[11px] text-on-surface-variant">
                                  <span className="text-red-300">− live</span> ·{" "}
                                  <span className="text-emerald-300">+ this version</span>
                                </p>
                                <CompareView live={liveSections} revision={compare} />
                              </div>
                            )}
                          </li>
                        )
                      })}
                    </ul>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
