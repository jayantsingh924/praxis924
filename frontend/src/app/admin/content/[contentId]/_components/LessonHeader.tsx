/*
 * Praxis924 — admin: lesson detail header (sticky actions + inline metadata edit).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Redesigned 2026-08-16 (second pass): ONE contextual primary action, everything else behind
 * "More" — the page kept showing "generated"/"failed" as its own header badge AND again in a
 * dedicated Generation status line below, which is exactly the repeated-information complaint
 * this pass exists to fix. The header now only answers "what IS this" (3 badges: published?
 * grounded how? which version?) — generation's own state lives in ONE place, the Generation
 * status line lower on the page.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import Link from "next/link"
import {
  ArrowLeft, Sparkles, Send, Trash2, Loader2, RefreshCw, Wand2, Pencil, Check, X, Square,
  MoreHorizontal, Eye,
} from "lucide-react"
import { LessonDetail, LessonLevel } from "@/domains/curriculum/types"
import { StatusBadge, GroundingBadge } from "@/domains/curriculum/components/badges"
import type { LessonBusy } from "../_hooks/useLesson"
import { regenerateLessonWarning } from "@/domains/curriculum/lib/regenerate-confirm"

const inputCls =
  "h-10 w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"

export function LessonHeader({
  lesson,
  groundingMode,
  hasDraft,
  draftRevisionId,
  cancelRequested,
  busy,
  onGenerate,
  onCancelGeneration,
  onFillGaps,
  onPublish,
  onDelete,
  onSaveMeta,
}: {
  lesson: LessonDetail
  /** From /provenance — undefined while it loads, so the badge stays hidden rather than
   *  briefly claiming "standard generation" for a research-grounded lesson. */
  groundingMode?: string | null
  /** Whether an unpublished draft is currently waiting — the header's primary action must
   *  never compete with "Review Draft" (the Draft card's own primary), so it steps back to a
   *  plain "Regenerate" here rather than repeating Publish. */
  hasDraft?: boolean
  /** The open draft's revision id, when there is one — reused as-is by "Preview as learner"
   *  so there is exactly ONE preview mechanism (the same route the Draft card's "Review
   *  Draft" link uses), never a second implementation. */
  draftRevisionId?: string | null
  cancelRequested?: boolean
  busy: LessonBusy
  onGenerate: () => void
  onCancelGeneration: () => void
  onFillGaps: () => void
  onPublish: () => void
  onDelete: () => void
  onSaveMeta: (p: { title?: string; topic?: string; level?: LessonLevel; summary?: string }) => Promise<void>
}) {
  const [editing, setEditing] = useState(false)
  const [title, setTitle] = useState(lesson.title)
  const [topic, setTopic] = useState(lesson.topic || "")
  const [level, setLevel] = useState<LessonLevel>(lesson.level)
  const [summary, setSummary] = useState(lesson.summary || "")
  const [saving, setSaving] = useState(false)
  const [moreOpen, setMoreOpen] = useState(false)
  const moreRef = useRef<HTMLDivElement>(null)

  const generating = lesson.generation_status === "generating"
  const generated = lesson.generation_status === "generated"
  const failed = lesson.generation_status === "failed"
  const published = lesson.status === "published"

  useEffect(() => {
    if (!moreOpen) return
    const onDocClick = (e: MouseEvent) => {
      if (moreRef.current && !moreRef.current.contains(e.target as Node)) setMoreOpen(false)
    }
    document.addEventListener("mousedown", onDocClick)
    return () => document.removeEventListener("mousedown", onDocClick)
  }, [moreOpen])

  const openEdit = () => {
    setTitle(lesson.title)
    setTopic(lesson.topic || "")
    setLevel(lesson.level)
    setSummary(lesson.summary || "")
    setEditing(true)
  }

  // Regenerate replaces authoring work (section prose + exercise wording),
  // never learner history — see domains/curriculum/lib/regenerate-confirm.ts for why the copy
  // lives there rather than inline: three call sites reach this same endpoint.
  const handleGenerate = () => {
    const warning = regenerateLessonWarning(lesson)
    if (warning && !confirm(warning)) return
    onGenerate()
  }

  const save = async () => {
    if (!title.trim()) return
    setSaving(true)
    try {
      await onSaveMeta({ title: title.trim(), topic: topic.trim(), level, summary: summary.trim() })
      setEditing(false)
    } catch {
      /* error surfaced by hook */
    } finally {
      setSaving(false)
    }
  }

  // ONE primary action, contextual — never two competing CTAs at once (design point 8):
  // generating -> Cancel; failed -> Retry; never-published-yet-but-ready -> Publish (the
  // ONLY place first publish can happen, since a never-published lesson has no draft
  // concept); a draft waiting -> nothing here at all, because the real next step ("Review
  // Draft") lives entirely in the Draft card below — showing "Regenerate" here too would be
  // exactly the two-competing-CTAs problem this pass exists to fix. Regenerate moves into
  // "More" for that one case. Otherwise -> Generate/Regenerate.
  const primary = generating
    ? "cancel"
    : failed
      ? "retry"
      : !published && generated
        ? "publish"
        : hasDraft
          ? "none"
          : "generate"

  // Draft waiting -> preview THAT (the ?preview= revision is what "Publish" would make live).
  // No draft but already published -> preview the live lesson learners see right now.
  // Neither -> nothing has been generated yet, so there is nothing to preview.
  const previewHref = draftRevisionId
    ? `/learn/lessons/${lesson.id}?preview=${draftRevisionId}`
    : published
      ? `/learn/lessons/${lesson.id}`
      : null

  // Sticky from md up only. On a phone the title, badges and actions wrap to most of the screen
  // height, so a sticky header left almost no room and permanently covered whatever scrolled
  // under it (the research "set up sources" link could not be clicked at all).
  return (
    <div className="relative md:sticky md:top-14 z-30 -mx-4 md:-mx-8 px-4 md:px-8 py-3 bg-[#0f1714]/85 backdrop-blur-xl border-b border-[#3a4a40]/15">
      <Link
        href={`/admin/frameworks/${lesson.framework_id}`}
        className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface"
      >
        <ArrowLeft className="w-4 h-4" /> Back to content
      </Link>

      <div className="flex items-start justify-between gap-4 flex-wrap mt-2">
        <div className="min-w-0">
          {editing ? (
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="text-2xl font-bold text-on-surface bg-transparent border-b border-primary/40 focus:outline-none focus:border-primary"
              autoFocus
            />
          ) : (
            <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
              {lesson.title}
              <button
                onClick={openEdit}
                className="text-on-surface-variant hover:text-primary transition-colors"
                title="Edit lesson details"
              >
                <Pencil className="w-4 h-4" />
              </button>
            </h1>
          )}
          {!editing && lesson.topic && <p className="text-sm text-on-surface-variant mt-0.5">{lesson.topic}</p>}
          {/* Exactly 3 badges: is it live, how was it grounded, which version — generation's
              OWN status lives in the Generation status line below, not duplicated here. */}
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            <StatusBadge status={lesson.status} />
            <GroundingBadge mode={groundingMode} />
            <span className="text-xs text-on-surface-variant">v{lesson.version}</span>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {/* Prominent and always first when there's anything to show — an admin should never
              have to go hunting in the Draft card or Workspace to see what a learner sees.
              Reuses the exact same ?preview= route "Review Draft" uses; hidden (not disabled)
              when nothing generated exists yet, since there is nothing to preview. */}
          {previewHref && (
            <a
              href={previewHref}
              target="_blank"
              rel="noopener noreferrer"
              data-testid="preview-as-learner"
              className="inline-flex items-center gap-2 px-4 h-10 rounded-lg border border-primary/40 text-primary font-bold hover:bg-primary/10 transition-all"
            >
              <Eye className="w-4 h-4" /> Preview as learner
            </a>
          )}
          {primary === "cancel" && (
            <button
              onClick={onCancelGeneration}
              disabled={busy !== null || cancelRequested}
              className="inline-flex items-center gap-2 px-4 h-10 rounded-lg border border-sky-500/30 text-sky-200 font-bold hover:bg-sky-500/20 transition-all disabled:opacity-60"
            >
              {cancelRequested ? <Loader2 className="w-4 h-4 animate-spin" /> : <Square className="w-4 h-4" />}
              {cancelRequested ? "Cancelling…" : "Cancel"}
            </button>
          )}
          {primary === "retry" && (
            <button
              onClick={handleGenerate}
              disabled={busy !== null}
              className="inline-flex items-center gap-2 px-4 h-10 rounded-lg bg-red-500/20 text-red-200 font-bold hover:bg-red-500/30 transition-all disabled:opacity-60"
            >
              <RefreshCw className="w-4 h-4" /> Retry Generation
            </button>
          )}
          {primary === "publish" && (
            <button
              onClick={onPublish}
              disabled={busy !== null}
              className="inline-flex items-center gap-2 px-4 h-10 rounded-lg bg-emerald-600/80 text-white font-bold hover:bg-emerald-600 transition-all disabled:opacity-50"
            >
              <Send className="w-4 h-4" /> {busy === "publish" ? "Publishing…" : "Publish"}
            </button>
          )}
          {primary === "generate" && (
            // A small "Standard generation" caption underneath — so this button is never
            // confused with Research & Generate lower on the page (design point 7): the two
            // controls now visibly say what each one uses, not just what it's called.
            <div className="flex flex-col items-center">
              <button
                onClick={handleGenerate}
                disabled={busy !== null}
                title={
                  published
                    ? "Generate a new AI draft — the published lesson stays live until you publish the draft"
                    : generated
                      ? "Regenerate — replaces all sections and exercises (the current version is saved to history first)"
                      : undefined
                }
                className="inline-flex items-center gap-2 px-4 h-10 rounded-lg bg-primary-container text-on-primary-container font-bold hover:bg-primary transition-all disabled:opacity-60"
              >
                {generated ? <RefreshCw className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
                {published ? "Generate AI draft" : generated ? "Regenerate" : "Generate"}
              </button>
              <span className="mt-0.5 text-[10px] text-on-surface-variant/70">Standard generation</span>
            </div>
          )}

          {/* Everything else — Improve Missing Parts, Delete — behind one "More" menu, so
              the header never shows more than one obvious thing to click. */}
          <div className="relative" ref={moreRef}>
            <button
              onClick={() => setMoreOpen((v) => !v)}
              disabled={busy !== null}
              aria-expanded={moreOpen}
              title="More actions"
              className="inline-flex items-center justify-center w-10 h-10 rounded-lg border border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface hover:bg-[#1d2a23] transition-all disabled:opacity-60"
            >
              <MoreHorizontal className="w-4 h-4" />
            </button>
            {moreOpen && (
              <div className="absolute right-0 top-11 z-40 w-56 rounded-lg border border-[#3a4a40]/30 bg-[#18221d] shadow-xl py-1">
                {primary === "none" && (
                  <button
                    onClick={() => { setMoreOpen(false); handleGenerate() }}
                    disabled={busy !== null}
                    title="A draft is already waiting — see the Draft card below to review it"
                    className="w-full flex items-center gap-2 px-3 h-9 text-sm text-on-surface hover:bg-[#1d2a23] transition-colors disabled:opacity-50"
                  >
                    <RefreshCw className="w-4 h-4" /> Regenerate
                  </button>
                )}
                <button
                  onClick={() => { setMoreOpen(false); onFillGaps() }}
                  disabled={busy !== null || generating}
                  className="w-full flex items-center gap-2 px-3 h-9 text-sm text-on-surface hover:bg-[#1d2a23] transition-colors disabled:opacity-50"
                >
                  {busy === "fill" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
                  Improve missing parts
                </button>
                {primary !== "publish" && (
                  <button
                    onClick={() => { setMoreOpen(false); onPublish() }}
                    disabled={busy !== null || !generated || published}
                    title={published ? "Already published" : !generated ? "Generate before publishing" : "Publish"}
                    className="w-full flex items-center gap-2 px-3 h-9 text-sm text-on-surface hover:bg-[#1d2a23] transition-colors disabled:opacity-50"
                  >
                    <Send className="w-4 h-4" /> {published ? "Published" : "Publish"}
                  </button>
                )}
                <div className="my-1 border-t border-[#3a4a40]/20" />
                <button
                  onClick={() => { setMoreOpen(false); onDelete() }}
                  disabled={busy !== null}
                  className="w-full flex items-center gap-2 px-3 h-9 text-sm text-red-300 hover:bg-red-500/10 transition-colors disabled:opacity-50"
                >
                  {busy === "delete" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                  Delete lesson
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {editing && (
        <div className="mt-3 grid sm:grid-cols-2 gap-2 bg-[#18221d] border border-primary/30 rounded-lg p-3">
          <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Topic" className={inputCls} />
          <select value={level} onChange={(e) => setLevel(e.target.value as LessonLevel)} className={inputCls}>
            <option value="basic">Basic</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <input
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            placeholder="Summary (optional)"
            className={`${inputCls} sm:col-span-2`}
          />
          <div className="sm:col-span-2 flex items-center gap-2">
            <button
              onClick={save}
              disabled={saving || !title.trim()}
              className="h-9 px-4 inline-flex items-center gap-1.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
            >
              <Check className="w-4 h-4" /> {saving ? "Saving…" : "Save details"}
            </button>
            <button
              onClick={() => setEditing(false)}
              className="h-9 px-3 inline-flex items-center gap-1.5 rounded-lg text-on-surface-variant hover:bg-[#233029] text-sm transition-colors"
            >
              <X className="w-4 h-4" /> Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
