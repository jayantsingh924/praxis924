/*
 * Praxis924 — admin: lesson version history (undo for AI actions).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * Every AI action snapshots the lesson BEFORE overwriting it, so this panel is where an
 * accidental Regenerate stops being fatal. Restoring is itself snapshotted — the author
 * can always get back to whatever they had a moment ago.
 *
 * The list renders from stored counts (never payloads); a payload is fetched only when a
 * row is expanded for preview.
 */
"use client"

import { useEffect, useState } from "react"
import { History, RotateCcw, ChevronDown, ChevronRight, Loader2, FileText, Send, Trash2, Sparkles } from "lucide-react"
import { adminService, extractError, LessonRevision, LessonRevisionDetail } from "../../../../../services/admin-service"

const REASON_LABEL: Record<string, { label: string; cls: string }> = {
  regenerate: { label: "AI regenerate", cls: "text-amber-300 bg-amber-500/15" },
  fill_gaps: { label: "Fill gaps", cls: "text-sky-300 bg-sky-500/15" },
  revise_section: { label: "AI revise", cls: "text-sky-300 bg-sky-500/15" },
  manual_edit: { label: "Manual edit", cls: "text-emerald-300 bg-emerald-500/15" },
  restore: { label: "Restore", cls: "text-primary bg-primary/15" },
  ai_draft: { label: "AI draft", cls: "text-primary bg-primary/15" },
  sync_pull: { label: "Content sync", cls: "text-slate-300 bg-slate-500/15" },
}

function when(iso?: string | null): string {
  if (!iso) return ""
  const ms = Date.now() - new Date(iso).getTime()
  const m = Math.round(ms / 60000)
  if (m < 1) return "just now"
  if (m < 60) return `${m} min ago`
  const h = Math.round(m / 60)
  if (h < 24) return `${h}h ago`
  return new Date(iso).toLocaleDateString()
}

export function VersionHistory({ contentId, onRestored }: { contentId: string; onRestored: () => void }) {
  const [open, setOpen] = useState(false)
  const [rows, setRows] = useState<LessonRevision[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [restoring, setRestoring] = useState<string | null>(null)
  const [preview, setPreview] = useState<LessonRevisionDetail | null>(null)
  const [previewing, setPreviewing] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    try {
      setRows(await adminService.listLessonRevisions(contentId))
      setError(null)
    } catch (e) {
      setError(extractError(e, "Could not load version history"))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open && rows.length === 0) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  const showPreview = async (id: string) => {
    if (preview?.id === id) {
      setPreview(null)
      return
    }
    setPreviewing(id)
    try {
      setPreview(await adminService.getLessonRevision(contentId, id))
    } catch (e) {
      setError(extractError(e, "Could not load that version"))
    } finally {
      setPreviewing(null)
    }
  }

  const publishDraft = async (rev: LessonRevision) => {
    if (!confirm(`Publish v${rev.revision_number} to learners? The current live content is saved to history first, so you can undo this.`)) return
    setRestoring(rev.id)
    try {
      await adminService.publishLessonDraft(contentId, rev.id)
      await load()
      onRestored()
    } catch (e) {
      setError(extractError(e, "Could not publish the draft"))
    } finally {
      setRestoring(null)
    }
  }

  const discardDraft = async (rev: LessonRevision) => {
    if (!confirm(`Discard this AI draft? It was never live, so nothing learners saw is affected.`)) return
    setRestoring(rev.id)
    try {
      await adminService.discardLessonDraft(contentId, rev.id)
      await load()
    } catch (e) {
      setError(extractError(e, "Could not discard the draft"))
    } finally {
      setRestoring(null)
    }
  }

  const restore = async (rev: LessonRevision) => {
    // The restore is snapshotted server-side, so this is reversible — the confirm is
    // about intent ("you are replacing what's on screen"), not about danger.
    if (!confirm(`Restore v${rev.revision_number}? The current content is saved as a new version first, so you can undo this.`)) return
    setRestoring(rev.id)
    try {
      await adminService.restoreLessonRevision(contentId, rev.id)
      await load()
      onRestored()
    } catch (e) {
      setError(extractError(e, "Restore failed"))
    } finally {
      setRestoring(null)
    }
  }

  return (
    <div className="rounded-xl border border-[#3a4a40]/30 bg-surface">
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
        <span className="font-bold text-on-surface group-hover:text-primary transition-colors">
          Version history
        </span>
        {rows.length > 0 && (
          <span className="text-[11px] text-on-surface-variant">({rows.length})</span>
        )}
        <span className="ml-auto text-[11px] text-on-surface-variant hidden sm:inline">
          every AI action is undoable
        </span>
      </button>

      {open && (
        <div className="border-t border-[#3a4a40]/20 px-4 py-3">
          {error && <p className="text-xs text-red-300 mb-2">{error}</p>}
          {rows.some((r) => r.is_draft) && (
            <div className="mb-2 flex items-start gap-2 rounded-lg border border-primary/30 bg-primary/[0.08] px-3 py-2">
              <Sparkles className="w-3.5 h-3.5 text-primary mt-0.5 shrink-0" />
              <p className="text-[12px] text-on-surface">
                An AI draft is waiting. Learners still see the published version — preview it, then
                Publish when you are happy, or Discard it.
              </p>
            </div>
          )}
          {loading ? (
            <p className="text-sm text-on-surface-variant">Loading…</p>
          ) : rows.length === 0 ? (
            <p className="text-sm text-on-surface-variant">
              No earlier versions yet. The next AI action on this lesson will save one automatically.
            </p>
          ) : (
            <ul className="space-y-1.5 max-h-[320px] overflow-y-auto">
              {rows.map((r) => {
                const meta = REASON_LABEL[r.reason] ?? { label: r.reason, cls: "text-slate-300 bg-slate-500/15" }
                const isPreview = preview?.id === r.id
                return (
                  <li
                    key={r.id}
                    className={`rounded-lg border bg-[#0f1714] ${r.is_draft ? "border-primary/40 ring-1 ring-primary/20" : "border-[#3a4a40]/25"}`}
                  >
                    <div className="flex flex-wrap items-center gap-2 px-3 py-2">
                      <span className="text-sm font-bold text-on-surface shrink-0">v{r.revision_number}</span>
                      <span className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${meta.cls}`}>
                        {meta.label}
                      </span>
                      <span className="text-[11px] text-on-surface-variant">
                        {r.section_count} sections · {r.exercise_count} exercises · {r.content_chars.toLocaleString()} chars
                      </span>
                      <span className="text-[11px] text-on-surface-variant/70">{when(r.created_at)}</span>
                      {r.note && <span className="text-[11px] text-on-surface-variant/70 italic">{r.note}</span>}
                      <div className="ml-auto flex items-center gap-1.5">
                        <button
                          onClick={() => showPreview(r.id)}
                          className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-[11px] text-on-surface-variant hover:text-on-surface transition-colors"
                        >
                          {previewing === r.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <FileText className="w-3 h-3" />}
                          {isPreview ? "Hide" : "Preview"}
                        </button>
                        {r.is_draft ? (
                          <>
                            <button
                              onClick={() => publishDraft(r)}
                              disabled={restoring === r.id}
                              className="h-7 px-2 inline-flex items-center gap-1 rounded-md bg-primary text-on-surface text-[11px] font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50"
                            >
                              {restoring === r.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <Send className="w-3 h-3" />}
                              Publish
                            </button>
                            <button
                              onClick={() => discardDraft(r)}
                              disabled={restoring === r.id}
                              className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-[11px] text-on-surface-variant hover:text-red-300 transition-colors disabled:opacity-50"
                            >
                              <Trash2 className="w-3 h-3" /> Discard
                            </button>
                          </>
                        ) : (
                          <button
                            onClick={() => restore(r)}
                            disabled={restoring === r.id}
                            className="h-7 px-2 inline-flex items-center gap-1 rounded-md bg-primary/15 text-primary text-[11px] font-semibold hover:bg-primary/25 transition-colors disabled:opacity-50"
                          >
                            {restoring === r.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <RotateCcw className="w-3 h-3" />}
                            Restore
                          </button>
                        )}
                      </div>
                    </div>
                    {isPreview && preview && (
                      <div className="border-t border-[#3a4a40]/20 px-3 py-2 space-y-2">
                        {(preview.sections ?? []).map((s, i) => (
                          <div key={i}>
                            <p className="text-[10px] uppercase tracking-wide text-on-surface-variant">
                              {s.section_type.replace(/_/g, " ")}
                            </p>
                            <pre className="mt-0.5 max-h-40 overflow-y-auto whitespace-pre-wrap break-words text-[11px] leading-5 text-on-surface-variant/90">
                              {(s.content || "").slice(0, 1200)}
                              {(s.content || "").length > 1200 ? "…" : ""}
                            </pre>
                          </div>
                        ))}
                      </div>
                    )}
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
