/*
 * Praxis924 — admin: lesson detail header (sticky actions + inline metadata edit).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useState } from "react"
import Link from "next/link"
import { ArrowLeft, Sparkles, Send, Trash2, Loader2, RefreshCw, Wand2, Pencil, Check, X } from "lucide-react"
import { LessonDetail, LessonLevel } from "../../../../../services/admin-service"
import { LevelBadge, GenBadge, StatusBadge, GroundingBadge } from "../../../../../components/badges"
import type { LessonBusy } from "../_hooks/useLesson"
import { regenerateLessonWarning } from "../../../_lib/regenerate-confirm"

const inputCls =
  "h-10 w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary"

export function LessonHeader({
  lesson,
  groundingMode,
  busy,
  onGenerate,
  onFillGaps,
  onPublish,
  onDelete,
  onSaveMeta,
}: {
  lesson: LessonDetail
  /** From /provenance — undefined while it loads, so the badge stays hidden rather than
   *  briefly claiming "standard generation" for a research-grounded lesson. */
  groundingMode?: string | null
  busy: LessonBusy
  onGenerate: () => void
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

  const generating = lesson.generation_status === "generating"
  const generated = lesson.generation_status === "generated"
  const failed = lesson.generation_status === "failed"
  const published = lesson.status === "published"

  const openEdit = () => {
    setTitle(lesson.title)
    setTopic(lesson.topic || "")
    setLevel(lesson.level)
    setSummary(lesson.summary || "")
    setEditing(true)
  }

  // Regenerate replaces authoring work (section prose + exercise wording),
  // never learner history — see _lib/regenerate-confirm.ts for why the copy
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

  return (
    <div className="sticky top-14 z-30 -mx-4 md:-mx-8 px-4 md:px-8 py-3 bg-[#0f1714]/85 backdrop-blur-xl border-b border-[#3a4a40]/15">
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
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            <LevelBadge level={lesson.level} />
            <GenBadge status={lesson.generation_status} />
            <StatusBadge status={lesson.status} />
            {/* A DIFFERENT axis from the three above: generated = the pipeline ran,
                published = learners see it, this = what the pipeline was given. */}
            <GroundingBadge mode={groundingMode} />
            <span className="text-xs text-on-surface-variant">v{lesson.version}</span>
          </div>
        </div>

        {/* flex-wrap: 4 buttons don't fit one row on a 375-414px phone even
            though the outer header already wraps this whole cluster below
            the title — without this the cluster itself still overflows. */}
        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={handleGenerate}
            disabled={busy !== null || generating}
            title={
              published
                ? "Generate a new AI draft — the published lesson stays live until you publish the draft"
                : generated
                  ? "Regenerate — replaces all sections and exercises (the current version is saved to the Workspace first)"
                  : undefined
            }
            className="inline-flex items-center gap-2 px-4 h-10 rounded-lg bg-primary-container text-on-primary-container font-bold hover:bg-primary transition-all disabled:opacity-60"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : generated || failed ? <RefreshCw className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
            {generating
              ? "Generating…"
              : failed
                ? "Retry"
                // On a published lesson this creates a DRAFT — "Regenerate" carried a
                // fear of overwriting that the backend no longer permits, and a button
                // should name what it does (owner, 2026-08-06).
                : published
                  ? "Generate AI draft"
                  : generated
                    ? "Regenerate"
                    : "Generate with AI"}
          </button>
          <button
            onClick={onFillGaps}
            disabled={busy !== null || generating}
            title="Only generates missing content. Existing work won't change."
            className="inline-flex items-center gap-2 px-4 h-10 rounded-lg border border-primary/30 text-on-surface hover:bg-[#1d2a23] transition-all disabled:opacity-60"
          >
            {busy === "fill" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Wand2 className="w-4 h-4" />}
            {busy === "fill" ? "Improving…" : "Improve Missing Parts"}
          </button>
          <button
            onClick={onPublish}
            disabled={busy !== null || !generated || published}
            title={published ? "Already published" : !generated ? "Generate before publishing" : "Publish"}
            className="inline-flex items-center gap-2 px-4 h-10 rounded-lg bg-emerald-600/80 text-white font-bold hover:bg-emerald-600 transition-all disabled:opacity-50"
          >
            <Send className="w-4 h-4" /> {busy === "publish" ? "Publishing…" : published ? "Published" : "Publish"}
          </button>
          <button
            onClick={onDelete}
            disabled={busy !== null}
            className="inline-flex items-center justify-center w-10 h-10 rounded-lg text-on-surface-variant hover:text-red-300 hover:bg-red-500/10 transition-all disabled:opacity-60"
            title="Delete lesson"
          >
            {busy === "delete" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
          </button>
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
