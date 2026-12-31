/*
 * Praxis924 — the lesson text: one part at a time while learning, all of it on one page for revision.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useMemo, useState } from "react"
import { Check, ChevronDown, Lightbulb } from "lucide-react"
import type { LearnerLesson } from "@/domains/curriculum/api/content-service"
import { summarizeCitations } from "@/domains/curriculum/lib/citation-display"
import { SECTION_LABELS, type Citation } from "@/domains/curriculum/types"
import { Markdown } from "@/shared/ui/markdown/markdown"
import { ExplainDifferently } from "./explain-differently"
import { LEARN_PART_INTROS, LEARN_PART_LABELS, type LearnPart, type learnParts } from "../../lib/lesson-steps"

/** For each glossary term, find the FIRST section (in display order) whose raw
 * markdown bolds it, and return {sectionId -> Set<lowercased term>} for just
 * that one section — the badge should only ever appear once per lesson. Pure
 * function computed once per lesson (not render-time state), so it's immune to
 * React StrictMode's dev-mode double-render. */
function computeGlossaryHighlights(
  glossary: LearnerLesson["glossary"], sections: LearnerLesson["sections"],
): Record<string, Set<string>> {
  const remaining = new Set((glossary || []).map((g) => g.term.trim().toLowerCase()))
  const bySection: Record<string, Set<string>> = {}
  const boldRegex = /\*\*(.+?)\*\*/g
  for (const s of sections) {
    const found = new Set<string>()
    let m: RegExpExecArray | null
    boldRegex.lastIndex = 0
    while ((m = boldRegex.exec(s.content || "")) !== null) {
      const key = m[1].trim().toLowerCase()
      if (remaining.has(key)) {
        found.add(key)
        remaining.delete(key)
      }
    }
    bySection[s.id] = found
  }
  return bySection
}

/** Every section is always in the page and only hidden, so search engines and Ctrl+F on the
 *  whole-lesson view get all of it. */
export function LessonLearn({
  lesson, parts, part, isRead, onSuggestEdit,
}: {
  lesson: LearnerLesson
  parts: ReturnType<typeof learnParts>
  /** The open part, or "all" for revision. */
  part: LearnPart | "all"
  isRead: (p: LearnPart) => boolean
  onSuggestEdit?: (sectionId: string, note?: string) => void
}) {
  const highlights = useMemo(() => computeGlossaryHighlights(lesson.glossary, lesson.sections), [lesson])
  const guided = part !== "all"
  return (
    <div className="space-y-8">
      {!guided && (
        <nav aria-label="Sections of the lesson" className="flex flex-wrap gap-2">
          {parts.flatMap((p) => p.sections).map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => document.getElementById(`section-${s.id}`)?.scrollIntoView({ block: "start" })}
              className="min-h-11 rounded-lg border border-[#3a4a40]/40 px-3 text-xs font-semibold text-on-surface-variant transition-colors hover:border-primary/40 hover:text-on-surface sm:min-h-9"
            >
              {SECTION_LABELS[s.section_type] || s.section_type}
            </button>
          ))}
        </nav>
      )}
      {parts.map((p, i) => (
        <div key={p.key} hidden={guided && p.key !== part}>
          {guided && (
            <header className="mb-8">
              {/* Where the learner is, not a menu: Next is the one way onward. */}
              {parts.length > 1 && (
                <div className="mb-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-on-surface-variant">
                  <span className="font-semibold">Part {i + 1} of {parts.length}</span>
                  <ol aria-label="Parts of the lesson" className="flex flex-wrap items-center gap-x-2">
                    {parts.map((q, n) => (
                      <li
                        key={q.key}
                        aria-current={q.key === p.key ? "step" : undefined}
                        className={`flex items-center gap-1 ${q.key === p.key ? "font-bold text-primary" : ""}`}
                      >
                        {n > 0 && <span aria-hidden="true" className="mr-1 text-on-surface-variant/50">→</span>}
                        {LEARN_PART_LABELS[q.key]}
                        {isRead(q.key) && <Check className="h-3 w-3 text-emerald-300" role="img" aria-label="read" />}
                      </li>
                    ))}
                  </ol>
                </div>
              )}
              <h2 className="text-2xl font-bold tracking-tight text-on-surface sm:text-3xl">{LEARN_PART_INTROS[p.key].title}</h2>
              <p className="mt-2 text-on-surface-variant">{LEARN_PART_INTROS[p.key].hint}</p>
            </header>
          )}
          <div className="space-y-12">
            {p.sections.map((s) => {
              // While learning, one heading is enough: the part's own above, or the one the text opens with.
              const named = guided && (p.sections.length === 1 || /^\s*#{1,6}\s/.test(s.content || ""))
              return (
                // The recap is one short thought, so it stands apart from the points it ties together.
                <section
                  key={s.id}
                  id={`section-${s.id}`}
                  className={`scroll-mt-20 ${s.section_type === "summary" ? "rounded-2xl border border-[#3a4a40]/30 bg-[#18221d] p-5 sm:p-6" : ""}`}
                >
                  <h2 className={`mb-4 items-center gap-2.5 text-xl font-bold text-primary ${named ? "hidden" : "flex"}`}>
                    <span className="h-5 w-1 rounded-full bg-gradient-to-b from-[#10e0a0] to-[#10c98c]" />
                    {SECTION_LABELS[s.section_type] || s.section_type}
                  </h2>
                  {s.section_type === "key_principles" ? (
                    <Markdown pointCards collapsibleCode glossary={lesson.glossary} glossaryHighlight={highlights[s.id]}>
                      {s.content || ""}
                    </Markdown>
                  ) : (
                    <SectionText
                      lesson={lesson}
                      section={s}
                      highlight={highlights[s.id]}
                      onReport={onSuggestEdit && ((note) => onSuggestEdit(s.id, note))}
                    />
                  )}
                  {onSuggestEdit && (
                    <button
                      type="button"
                      onClick={() => onSuggestEdit(s.id)}
                      title="Suggest an edit to this section"
                      className="mt-3 inline-flex min-h-11 items-center gap-1 text-[11px] text-on-surface-variant transition-colors hover:text-primary sm:min-h-9"
                    >
                      <Lightbulb className="h-3.5 w-3.5" /> Suggest an edit
                    </button>
                  )}
                </section>
              )
            })}
          </div>
          {guided && i < parts.length - 1 && LEARN_PART_INTROS[p.key].then && (
            <p className="mt-10 font-semibold text-on-surface">{LEARN_PART_INTROS[p.key].then}</p>
          )}
        </div>
      ))}
    </div>
  )
}

/** A section's text, with "Explain in simpler words" after each block the server marked. */
function SectionText({
  lesson, section, highlight, onReport,
}: {
  lesson: LearnerLesson
  section: LearnerLesson["sections"][number]
  highlight: Set<string>
  onReport?: (note: string) => void
}) {
  // collapsibleCode is safe because the section is complete at mount, never streamed.
  const markdown = (text: string) => (
    <Markdown reading glossary={lesson.glossary} glossaryHighlight={highlight} collapsibleCode>{text}</Markdown>
  )
  const lines = (section.content || "").split("\n")
  const blocks = section.explain_blocks ?? []
  const rest = lines.slice(blocks.at(-1)?.end_line ?? 0).join("\n")
  return (
    <div className="space-y-9">
      {blocks.map((b, i) => (
        <div key={b.end_line}>
          {markdown(lines.slice(i ? blocks[i - 1].end_line : 0, b.end_line).join("\n"))}
          <ExplainDifferently key={b.id} lessonId={lesson.id} blockId={b.id} onReport={onReport} />
        </div>
      ))}
      {rest.trim() && markdown(rest)}
    </div>
  )
}

/** Where the lesson's facts came from: the main source, and the rest on request. */
export function LessonSources({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = useState(false)
  // Hides scraped page furniture ("genindex", "Report a bug"); the stored citations are untouched.
  const { visible, primaryName, moreCount } = summarizeCitations(citations)
  if (visible.length === 0) return null
  return (
    <section className="rounded-2xl border border-[#3a4a40]/20 bg-[#18221d] p-6">
      <h2 className="mb-1 flex items-center gap-2 text-lg font-bold text-primary">
        <span className="h-4 w-1 rounded-full bg-gradient-to-b from-[#10e0a0] to-[#10c98c]" />
        Sources
      </h2>
      <p className="mb-3 text-xs text-on-surface-variant">Grounded on the following material retrieved via vector search.</p>
      {open ? (
        <>
          <ol className="space-y-2">{visible.map((c, i) => <CitationItem key={c.id} c={c} index={i + 1} />)}</ol>
          <button type="button" onClick={() => setOpen(false)} className="mt-2 text-xs text-on-surface-variant transition-colors hover:text-primary">
            Show less
          </button>
        </>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">{primaryName}</span>
          {moreCount > 0 && (
            <button
              type="button"
              onClick={() => setOpen(true)}
              className="rounded-full border border-[#3a4a40]/40 px-2.5 py-1 text-xs font-semibold text-on-surface-variant transition-colors hover:border-primary/40 hover:text-on-surface"
            >
              +{moreCount} more
            </button>
          )}
        </div>
      )}
    </section>
  )
}

function CitationItem({ c, index }: { c: Citation; index: number }) {
  const [expanded, setExpanded] = useState(false)
  const LONG = 220
  const isLong = c.snippet.length > LONG
  const shown = expanded || !isLong ? c.snippet : c.snippet.slice(0, LONG).trimEnd() + "…"
  // Relevance % is only meaningful for semantic (vector) matches that carry a score.
  const relevance = c.method === "vector" && typeof c.score === "number"
    ? Math.round(c.score * 100)
    : null

  return (
    <li className="bg-[#0f1714] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="shrink-0 w-5 h-5 rounded-full bg-primary/10 text-primary text-[11px] font-bold grid place-items-center">
            {index}
          </span>
          <span className="text-sm font-medium text-on-surface truncate">
            {c.source_name || "Source"}
          </span>
        </div>
        {relevance !== null && (
          <span className="shrink-0 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300">
            {relevance}% match
          </span>
        )}
      </div>
      <p className="text-sm text-on-surface-variant whitespace-pre-wrap break-words">{shown}</p>
      {isLong && (
        <button
          onClick={() => setExpanded((v) => !v)}
          className="mt-2 inline-flex items-center gap-1 text-xs text-primary hover:underline"
        >
          <ChevronDown className={`w-3.5 h-3.5 transition-transform ${expanded ? "rotate-180" : ""}`} />
          {expanded ? "Show less" : "Show more"}
        </button>
      )}
    </li>
  )
}
