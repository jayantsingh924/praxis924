/*
 * Praxis924 — admin: learner-language (Hindi) translation review panel.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Generate -> Draft -> admin review/edit -> Publish. AI-generated Hindi is
 * NEVER auto-published (owner ruling, Phase 3 brief) — Generate only ever
 * writes/updates DRAFT rows; Publish is the one button that makes them
 * learner-visible, and it is blocked per-row if a draft was translated
 * against an older lesson version than the one currently live (surfaced here
 * as "stale" / a blocked-count on publish).
 */
"use client"

import { useState } from "react"
import { Languages, Loader2, RefreshCw, Send, AlertTriangle, CheckCircle2 } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { TranslationReview } from "@/domains/curriculum/types"

const LANGUAGE = "hi" // only Hindi exists today; additive to add more later

export function TranslationPanel({ contentId }: { contentId: string }) {
  const [review, setReview] = useState<TranslationReview | null>(null)
  const [loaded, setLoaded] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<string | null>(null)
  const [editing, setEditing] = useState<Record<string, string>>({})

  const load = async () => {
    setBusy(true)
    setError(null)
    try {
      const r = await adminService.getTranslationReview(contentId, LANGUAGE)
      setReview(r)
      setLoaded(true)
    } catch {
      setError("Could not load the translation review.")
    } finally {
      setBusy(false)
    }
  }

  const generate = async () => {
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const r = await adminService.generateTranslation(contentId, LANGUAGE)
      setResult(
        `Generated ${r.translated_sections} section(s) + ${r.translated_exercises} exercise(s) as drafts.` +
          (r.failed.length ? ` ${r.failed.length} item(s) failed and were left untouched.` : ""),
      )
      await load()
    } catch (e: any) {
      setError(
        e?.response?.status === 503
          ? "The AI provider is unavailable — nothing was translated."
          : "Generation failed.",
      )
    } finally {
      setBusy(false)
    }
  }

  const saveSection = async (sectionId: string) => {
    const content = editing[sectionId]
    if (content === undefined) return
    setBusy(true)
    try {
      await adminService.updateTranslationSection(sectionId, LANGUAGE, content)
      await load()
    } finally {
      setBusy(false)
    }
  }

  const publish = async () => {
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const r = await adminService.publishTranslation(contentId, LANGUAGE)
      const blocked = r.blocked_sections.length + r.blocked_exercises.length
      setResult(
        `Published ${r.published_sections} section(s) + ${r.published_exercises} exercise(s).` +
          (blocked ? ` ${blocked} item(s) were BLOCKED (translated against an older version — regenerate first).` : ""),
      )
      await load()
    } catch {
      setError("Publish failed.")
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="rounded-lg border border-[#3a4a40]/20 bg-[#18221d] p-3 space-y-3">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant flex items-center gap-2">
          <Languages className="w-3.5 h-3.5" /> Hindi translation
        </h3>
        <div className="flex items-center gap-2">
          {!loaded && (
            <button onClick={load} disabled={busy} className="text-xs text-primary hover:underline disabled:opacity-40">
              Review current translation
            </button>
          )}
          <button
            onClick={generate}
            disabled={busy}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1.5 rounded-lg border border-[#3a4a40]/30 hover:border-primary/50 text-on-surface-variant hover:text-on-surface transition-colors disabled:opacity-40"
          >
            {busy ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
            Generate draft
          </button>
          {loaded && (
            <button
              onClick={publish}
              disabled={busy}
              className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1.5 rounded-lg bg-primary text-[#04261b] hover:opacity-90 transition-all disabled:opacity-40"
            >
              <Send className="w-3.5 h-3.5" /> Publish
            </button>
          )}
        </div>
      </div>

      {error && (
        <p className="text-xs text-red-300 flex items-center gap-1.5"><AlertTriangle className="w-3.5 h-3.5" /> {error}</p>
      )}
      {result && (
        <p className="text-xs text-emerald-300 flex items-center gap-1.5"><CheckCircle2 className="w-3.5 h-3.5" /> {result}</p>
      )}

      {review && (
        <div className="space-y-3">
          <p className="text-xs text-on-surface-variant">
            Lesson version {review.lesson_version}. A translation is only published for a
            language once every draft matches this version — a stale draft blocks Publish
            until regenerated.
          </p>

          {review.sections.map((s) => (
            <div key={s.section_id} className="rounded-md border border-[#3a4a40]/20 p-2 space-y-1.5">
              <div className="flex items-center gap-2 text-xs">
                <span className="font-semibold text-on-surface">{s.section_type}</span>
                {s.status && (
                  <span className={`px-1.5 py-0.5 rounded ${s.status === "published" ? "bg-emerald-500/15 text-emerald-300" : "bg-amber-500/15 text-amber-300"}`}>
                    {s.status}
                  </span>
                )}
                {s.stale && (
                  <span className="px-1.5 py-0.5 rounded bg-red-500/15 text-red-300">stale — regenerate</span>
                )}
                {!s.status && <span className="text-on-surface-variant/60">not translated yet</span>}
              </div>
              {s.status && (
                <>
                  <textarea
                    className="w-full text-xs bg-[#0d1512] border border-[#3a4a40]/20 rounded-md p-2 text-on-surface min-h-[100px]"
                    dir="auto"
                    value={editing[s.section_id] ?? s.content ?? ""}
                    onChange={(e) => setEditing((prev) => ({ ...prev, [s.section_id]: e.target.value }))}
                  />
                  <button
                    onClick={() => saveSection(s.section_id)}
                    disabled={busy || editing[s.section_id] === undefined}
                    className="text-xs text-primary hover:underline disabled:opacity-40 disabled:no-underline"
                  >
                    Save edit (reverts to draft)
                  </button>
                </>
              )}
            </div>
          ))}

          {review.exercises.length > 0 && (
            <div className="rounded-md border border-[#3a4a40]/20 p-2">
              <p className="text-xs font-semibold text-on-surface mb-1">
                Exercises ({review.exercises.filter((e) => e.status === "published").length} published /{" "}
                {review.exercises.length} total)
              </p>
              <ul className="text-xs text-on-surface-variant space-y-1">
                {review.exercises.map((e) => (
                  <li key={e.exercise_id} className="flex items-center gap-2">
                    <span className={`px-1.5 py-0.5 rounded ${e.status === "published" ? "bg-emerald-500/15 text-emerald-300" : e.status === "draft" ? "bg-amber-500/15 text-amber-300" : "bg-transparent"}`}>
                      {e.status || "not translated"}
                    </span>
                    {e.stale && <span className="px-1.5 py-0.5 rounded bg-red-500/15 text-red-300">stale</span>}
                    <span className="truncate">{e.question || e.english_question}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
