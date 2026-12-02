/*
 * Praxis924 — admin: informational lesson-progress sidebar (replaces the plain TOC).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Purely informational — it reflects the state of the lesson's authoring surfaces
 * and NEVER gates Publish (quality review is advisory-only). "Ready to publish" is a
 * reassurance derived from generation status alone, not from quality findings.
 */
"use client"

import { CheckCircle2, Circle, AlertTriangle, Send } from "lucide-react"
import { LessonDetail, LessonReviewRun } from "../../../../../services/admin-service"

function Row({ state, label }: { state: "ok" | "warn" | "todo"; label: string }) {
  const Icon = state === "warn" ? AlertTriangle : state === "ok" ? CheckCircle2 : Circle
  const cls = state === "warn" ? "text-amber-300" : state === "ok" ? "text-emerald-300" : "text-on-surface-variant/60"
  return (
    <div className="flex items-center gap-2 text-sm px-1 py-1">
      <Icon className={`w-4 h-4 shrink-0 ${cls}`} />
      <span className="text-on-surface-variant">{label}</span>
    </div>
  )
}

export function LessonProgress({ lesson, reviewRuns }: { lesson: LessonDetail; reviewRuns: LessonReviewRun[] }) {
  const sections = lesson.sections
  const contentComplete = sections.length > 0 && sections.every((s) => (s.content || "").trim().length > 0)
  const exerciseCount = lesson.exercises.length
  const latest = reviewRuns[0] ?? null
  const suggestionCount = latest?.ai_review?.suggestions?.length ?? 0
  const generated = lesson.generation_status === "generated"
  const published = lesson.status === "published"

  return (
    <aside className="hidden lg:block sticky top-32 self-start">
      <p className="text-[10px] uppercase tracking-widest text-on-surface-variant mb-2 px-1">Lesson progress</p>
      <div className="rounded-xl bg-[#18221d] border border-[#3a4a40]/25 p-2">
        <Row
          state={contentComplete ? "ok" : sections.length > 0 ? "warn" : "todo"}
          label={contentComplete ? "Content complete" : sections.length > 0 ? "Content incomplete" : "No content yet"}
        />
        <Row
          state={exerciseCount > 0 ? "ok" : "todo"}
          label={exerciseCount > 0 ? `Exercises ready (${exerciseCount})` : "No exercises yet"}
        />
        <Row
          state={latest == null ? "todo" : suggestionCount > 0 ? "warn" : "ok"}
          label={
            latest == null
              ? "Not reviewed"
              : suggestionCount > 0
                ? `${suggestionCount} open suggestion${suggestionCount === 1 ? "" : "s"}`
                : "No open suggestions"
          }
        />

        {/* Reassurance line — never a gate. Advisory suggestions do not block publish. */}
        <div className="mt-2 pt-2 border-t border-[#3a4a40]/20 flex items-center gap-2 px-1 text-sm">
          <Send className={`w-4 h-4 shrink-0 ${published ? "text-emerald-300" : generated ? "text-primary" : "text-on-surface-variant/60"}`} />
          <span className={published || generated ? "text-on-surface" : "text-on-surface-variant"}>
            {published ? "Published" : generated ? "Ready to publish" : "Not generated yet"}
          </span>
        </div>
      </div>
    </aside>
  )
}
