/*
 * Praxis924 — admin: the author's Workspace (drafts + history for one lesson).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * AI proposes, authors publish. A published lesson's generation lands here as a DRAFT;
 * learners keep reading the live version until an author publishes it. History is the
 * other half: every overwrite snapshots first, so nothing an author wrote is ever lost.
 *
 * Two deliberate UX rules from the owner (2026-08-06):
 *  - Speak like an author, not a database. "AI draft · 2 min ago · Not published",
 *    never "v5 · 11,058 chars".
 *  - Compare is the primary way to judge a draft — an author asks "what changed?",
 *    not "show me the markdown".
 */
"use client"

import { useEffect, useState } from "react"
import {
  History, RotateCcw, ChevronDown, ChevronRight, Loader2, GitCompare, Send, Trash2, Sparkles, Eye,
} from "lucide-react"
import {
  adminService, extractError, LessonRevision, LessonRevisionDetail, LessonSection,
} from "../../../../../services/admin-service"

/** What an author calls each entry. The `reason` codes are engineering vocabulary; this
 * table is the translation layer, and unknown codes fall back to something readable. */
const REASON_LABEL: Record<string, { label: string; cls: string }> = {
  ai_draft: { label: "AI draft", cls: "text-primary bg-primary/15" },
  regenerate: { label: "Replaced by AI", cls: "text-amber-300 bg-amber-500/15" },
  fill_gaps: { label: "Gaps filled by AI", cls: "text-sky-300 bg-sky-500/15" },
  revise_section: { label: "Revised by AI", cls: "text-sky-300 bg-sky-500/15" },
  manual_edit: { label: "Your edit", cls: "text-emerald-300 bg-emerald-500/15" },
  restore: { label: "Restored", cls: "text-primary bg-primary/15" },
  sync_pull: { label: "Synced from library", cls: "text-slate-300 bg-slate-500/15" },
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

/** Group by age, so an author scans "today / yesterday / earlier" instead of scrolling a
 * flat list of fifty versions. */
function ageBucket(iso?: string | null): string {
  if (!iso) return "Earlier"
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000)
  if (days <= 0) return "Today"
  if (days === 1) return "Yesterday"
  if (days <= 7) return "This week"
  return "Earlier"
}

const SECTION_LABEL: Record<string, string> = {
  main_explanation: "Main explanation",
  practical_explanation: "Practical",
  key_principles: "Key principles",
  summary: "Summary",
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

/** Collapse long runs of unchanged lines — an author wants the changes, with just enough
 * context to place them. */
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

/** Which sections a revision changes, in one line. Shown instead of the diff, because an
 * author needs "what moved?" before "show me every line". */
function changeSummary(live: LessonSection[], rev: LessonRevisionDetail): string {
  const liveByType = new Map(live.map((s) => [String(s.section_type), s.content || ""]))
  const changed: string[] = []
  for (const s of rev.sections || []) {
    const before = liveByType.get(s.section_type)
    if (before === undefined) changed.push(`${SECTION_LABEL[s.section_type] ?? s.section_type} (new)`)
    else if (before !== (s.content || "")) changed.push(SECTION_LABEL[s.section_type] ?? s.section_type)
  }
  if (changed.length === 0) return "No changes to the lesson text"
  return `Changes: ${changed.join(" · ")}`
}

function CompareView({ live, revision }: { live: LessonSection[]; revision: LessonRevisionDetail }) {
  const [expanded, setExpanded] = useState<Set<string>>(new Set())
  const liveByType = new Map(live.map((s) => [String(s.section_type), s.content || ""]))
  const revByType = new Map((revision.sections || []).map((s) => [s.section_type, s.content || ""]))
  // Array.from on each side, not spread: the project's TS target predates
  // downlevel Map iteration.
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
              {/* The line diff is opt-in: most authors want to know WHICH section moved,
                  not to read a patch. Only the few who want the patch should get one. */}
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
  contentId, liveSections, onChanged,
}: {
  contentId: string
  liveSections: LessonSection[]
  onChanged: () => void
}) {
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<"drafts" | "history">("drafts")
  const [rows, setRows] = useState<LessonRevision[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [compare, setCompare] = useState<LessonRevisionDetail | null>(null)
  const [draftDetail, setDraftDetail] = useState<LessonRevisionDetail | null>(null)

  const load = async () => {
    setLoading(true)
    try {
      const data = await adminService.listLessonRevisions(contentId)
      setRows(data)
      setTab(data.some((r) => r.is_draft) ? "drafts" : "history")
      setError(null)
    } catch (e) {
      setError(extractError(e, "Could not load the workspace"))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open && rows.length === 0) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  const drafts = rows.filter((r) => r.is_draft)
  const history = rows.filter((r) => !r.is_draft)

  // A draft's payload is fetched eagerly (there is at most one) so the row can say WHAT
  // changed without the author opening a diff they may not need.
  useEffect(() => {
    const d = drafts[0]
    if (!open || !d || draftDetail?.id === d.id) return
    adminService
      .getLessonRevision(contentId, d.id)
      .then(setDraftDetail)
      .catch(() => setDraftDetail(null))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, rows])

  const showCompare = async (id: string) => {
    if (compare?.id === id) {
      setCompare(null)
      return
    }
    setBusyId(id)
    try {
      setCompare(await adminService.getLessonRevision(contentId, id))
    } catch (e) {
      setError(extractError(e, "Could not load that version"))
    } finally {
      setBusyId(null)
    }
  }

  const act = async (id: string, fn: () => Promise<void>, refresh: boolean) => {
    setBusyId(id)
    try {
      await fn()
      setCompare(null)
      await load()
      if (refresh) onChanged()
    } catch (e) {
      setError(extractError(e, "That action did not go through"))
    } finally {
      setBusyId(null)
    }
  }

  const Row = ({ r }: { r: LessonRevision }) => {
    const meta = REASON_LABEL[r.reason] ?? { label: "Changed", cls: "text-slate-300 bg-slate-500/15" }
    const isCompare = compare?.id === r.id
    return (
      <li
        className={`rounded-lg border bg-[#0f1714] ${
          r.is_draft ? "border-primary/40 ring-1 ring-primary/20" : "border-[#3a4a40]/25"
        }`}
      >
        <div className="flex flex-wrap items-center gap-2 px-3 py-2">
          <span className={`text-[11px] font-semibold px-2 py-0.5 rounded ${meta.cls}`}>{meta.label}</span>
          <span className="text-[12px] text-on-surface">{when(r.created_at)}</span>
          <span className="text-[11px] text-on-surface-variant/70">
            {r.is_draft ? "Not published" : `${r.section_count} sections · ${r.exercise_count} exercises`}
          </span>
          {r.note && !r.is_draft && (
            <span className="text-[11px] text-on-surface-variant/60 italic">{r.note}</span>
          )}
          {r.is_draft && draftDetail?.id === r.id && (
            <span className="basis-full text-[11px] text-on-surface-variant">
              {changeSummary(liveSections, draftDetail)}
            </span>
          )}
          <div className="ml-auto flex items-center gap-1.5">
            <a
              // EVERY row previews ITS OWN content — a draft and a three-hour-old version
              // are both "show me this one as a student sees it". Linking history rows to
              // the plain lesson URL made every row render the live lesson, so they all
              // looked identical (caught by the owner, 2026-08-06).
              href={`/learn/lessons/${contentId}?preview=${r.id}`}
              target="_blank"
              rel="noopener noreferrer"
              className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-[11px] text-on-surface-variant hover:text-on-surface transition-colors"
              title={r.is_draft ? "Open this draft in the real learner UI" : "Open THIS version in the real learner UI"}
            >
              <Eye className="w-3 h-3" /> View as learner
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
            {r.is_draft ? (
              <>
                <button
                  onClick={() =>
                    act(r.id, () => adminService.publishLessonDraft(contentId, r.id), true)
                  }
                  disabled={busyId === r.id}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded-md bg-primary text-on-surface text-[11px] font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50"
                >
                  <Send className="w-3 h-3" /> Publish draft
                </button>
                <button
                  onClick={() => {
                    // The only destructive action here — a draft, once discarded, is gone
                    // (it was never live, so history has nothing to restore it from).
                    if (!confirm("Discard this AI draft? Learners never saw it, and it cannot be brought back."))
                      return
                    act(r.id, () => adminService.discardLessonDraft(contentId, r.id), false)
                  }}
                  disabled={busyId === r.id}
                  className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-[11px] text-on-surface-variant hover:text-red-300 transition-colors disabled:opacity-50"
                >
                  <Trash2 className="w-3 h-3" /> Discard
                </button>
              </>
            ) : (
              <button
                onClick={() =>
                  act(r.id, () => adminService.restoreLessonRevision(contentId, r.id), true)
                }
                disabled={busyId === r.id}
                className="h-7 px-2 inline-flex items-center gap-1 rounded-md bg-primary/15 text-primary text-[11px] font-semibold hover:bg-primary/25 transition-colors disabled:opacity-50"
              >
                <RotateCcw className="w-3 h-3" /> Restore
              </button>
            )}
          </div>
        </div>
        {isCompare && compare && (
          <div className="border-t border-[#3a4a40]/20 px-3 py-2">
            <p className="mb-2 text-[11px] text-on-surface-variant">
              <span className="text-red-300">− what is live now</span> ·{" "}
              <span className="text-emerald-300">+ {r.is_draft ? "what the draft proposes" : "what this version had"}</span>
            </p>
            <CompareView live={liveSections} revision={compare} />
          </div>
        )}
      </li>
    )
  }

  return (
    <div className="rounded-xl border border-[#3a4a40]/30 bg-surface" id="workspace">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-2 px-4 py-3 text-left group"
        aria-expanded={open}
      >
        {open ? (
          <ChevronDown className="w-4 h-4 text-on-surface-variant shrink-0" />
        ) : (
          <ChevronRight className="w-4 h-4 text-on-surface-variant shrink-0" />
        )}
        <History className="w-4 h-4 text-on-surface-variant shrink-0" />
        <span className="font-bold text-on-surface group-hover:text-primary transition-colors">Workspace</span>
        {drafts.length > 0 ? (
          <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-primary/15 text-primary">
            {drafts.length} draft waiting
          </span>
        ) : rows.length > 0 ? (
          <span className="text-[11px] text-on-surface-variant">({rows.length} versions)</span>
        ) : null}
        <span className="ml-auto text-[11px] text-on-surface-variant hidden sm:inline">
          drafts &amp; version history — nothing here is permanent
        </span>
      </button>

      {open && (
        <div className="border-t border-[#3a4a40]/20 px-4 py-3">
          {error && <p className="text-xs text-red-300 mb-2">{error}</p>}

          <div className="mb-3 flex items-center gap-1">
            {(["drafts", "history"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`h-7 px-3 rounded-md text-[12px] font-semibold capitalize transition-colors ${
                  tab === t
                    ? "bg-primary/15 text-primary"
                    : "text-on-surface-variant hover:text-on-surface"
                }`}
              >
                {t} {t === "drafts" ? (drafts.length ? `(${drafts.length})` : "") : history.length ? `(${history.length})` : ""}
              </button>
            ))}
          </div>

          {loading ? (
            <p className="text-sm text-on-surface-variant">Loading…</p>
          ) : tab === "drafts" ? (
            drafts.length === 0 ? (
              <p className="text-sm text-on-surface-variant">
                No draft waiting. Generating on a published lesson creates one here — learners keep
                seeing the live version until you publish it.
              </p>
            ) : (
              <>
                <div className="mb-2 flex items-start gap-2 rounded-lg border border-primary/30 bg-primary/[0.08] px-3 py-2">
                  <Sparkles className="w-3.5 h-3.5 text-primary mt-0.5 shrink-0" />
                  <p className="text-[12px] text-on-surface">
                    AI wrote a new version. View it as a learner, compare it with what is live, then
                    publish — or discard it. <b className="text-on-surface">Publishing shows it to learners
                    immediately.</b> Until then they are unaffected.
                  </p>
                </div>
                <ul className="space-y-1.5">
                  {drafts.map((r) => (
                    <Row key={r.id} r={r} />
                  ))}
                </ul>
              </>
            )
          ) : history.length === 0 ? (
            <p className="text-sm text-on-surface-variant">
              No earlier versions yet. Every AI action saves one automatically before it changes anything.
            </p>
          ) : (
            <div className="space-y-3 max-h-[340px] overflow-y-auto">
              {["Today", "Yesterday", "This week", "Earlier"].map((bucket) => {
                const inBucket = history.filter((r) => ageBucket(r.created_at) === bucket)
                if (inBucket.length === 0) return null
                return (
                  <div key={bucket}>
                    <p className="mb-1 text-[10px] uppercase tracking-wide text-on-surface-variant/60">
                      {bucket}
                    </p>
                    <ul className="space-y-1.5">
                      {inBucket.map((r) => (
                        <Row key={r.id} r={r} />
                      ))}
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
