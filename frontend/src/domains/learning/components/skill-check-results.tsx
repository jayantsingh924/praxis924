/*
 * Praxis924 — what the skill check found, and what it changed on the plan.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Renders `/diagnostic/results` as is. The verdict is the goal path's own status, so this can
 * never tell the learner something different from the plan below it.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import Link from "next/link"
import { CheckCircle2, ChevronDown, XCircle } from "lucide-react"
import { OptionText, QuestionText } from "@/shared/ui/markdown/question-text"
import { diagnosticService, SkillCheckResult, SkillCheckResults as Results } from "../api/goal-path-service"

const VERDICT: Record<string, { label: string; cls: string }> = {
  already_strong: { label: "You know this", cls: "text-emerald-300 bg-emerald-400/10" },
  needs_validation: { label: "Almost there", cls: "text-sky-300 bg-sky-400/10" },
  needs_learning: { label: "To learn", cls: "text-primary bg-primary/10" },
}
const CHECKING = { label: "Still checking", cls: "text-on-surface-variant bg-surface-container-high" }

const lessons = (n: number) => `${n} lesson${n === 1 ? "" : "s"}`

/** What this skill's answers did to the plan, in one sentence. */
export function planEffect(s: SkillCheckResult): string {
  if (s.status === "already_strong") {
    return s.removed_lessons.length
      ? `${lessons(s.removed_lessons.length)} came off your plan.`
      : "You don't need extra lessons for this."
  }
  const kept = s.kept_lessons.length ? `${lessons(s.kept_lessons.length)} on your plan` : "It stays on your plan"
  return s.status === "needs_validation" ? `${kept}. A little practice can still take it off.` : `${kept}.`
}

export function SkillVerdict({ result }: { result: SkillCheckResult }) {
  const v = result.settled ? VERDICT[result.status] ?? CHECKING : CHECKING
  return <span className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-semibold ${v.cls}`}>{v.label}</span>
}

/** The full record, on /goal. `refreshKey` changes when the plan was read again. */
export function SkillCheckResults({ refreshKey }: { refreshKey: unknown }) {
  const [results, setResults] = useState<Results | null>(null)
  useEffect(() => {
    let cancelled = false
    diagnosticService.results().then((r) => { if (!cancelled) setResults(r) }).catch(() => {})
    return () => { cancelled = true }
  }, [refreshKey])

  // The dashboard links to #skill-check, but this section loads after the page does.
  const section = useRef<HTMLElement>(null)
  const jumped = useRef(false)
  useEffect(() => {
    if (jumped.current || !section.current) return
    jumped.current = true
    if (window.location.hash === "#skill-check") section.current.scrollIntoView()
  }, [results])

  if (!results || results.skills.length === 0) return null
  return (
    <section ref={section} id="skill-check" data-testid="skill-check-results"
      className="scroll-mt-20 rounded-2xl border border-outline-variant/25 bg-surface-container-low p-5 sm:p-6 space-y-4">
      <div>
        <h2 className="text-base font-bold text-on-surface">What Lucy found in your skill check</h2>
        <p className="mt-1 text-sm text-on-surface-variant">
          You got {results.correct} of {results.answered} right.{" "}
          {results.removed_lessons > 0
            ? `${lessons(results.removed_lessons)} came off your plan because you already know them.`
            : "Nothing has come off your plan yet."}
        </p>
        <p className="mt-1 text-xs text-on-surface-variant">
          Two right answers show you know a skill, so its lessons come off. Two wrong answers, or
          &ldquo;I don&apos;t know&rdquo;, keep them on.
        </p>
      </div>
      <ul className="divide-y divide-outline-variant/15 rounded-xl border border-outline-variant/15 overflow-hidden">
        {results.skills.map((s) => <SkillRow key={s.skill_id} s={s} />)}
      </ul>
    </section>
  )
}

function SkillRow({ s }: { s: SkillCheckResult }) {
  return (
    <li>
      <details className="group bg-surface/40">
        <summary className="cursor-pointer select-none list-none flex items-center gap-3 px-3.5 py-3 hover:bg-surface-container transition-colors">
          <span className="min-w-0 flex-1">
            <span className="block text-sm font-medium text-on-surface">{s.skill_name}</span>
            <span className="block text-xs text-on-surface-variant mt-0.5">
              {s.correct} of {s.asked} right{s.settled ? `. ${planEffect(s)}` : " so far."}
              {s.practised_since && " Updated by your practice since."}
            </span>
          </span>
          <SkillVerdict result={s} />
          <ChevronDown className="w-4 h-4 shrink-0 text-on-surface-variant transition-transform group-open:rotate-180" />
        </summary>
        <div className="px-3.5 pb-4 space-y-4">
          <ol className="space-y-3">
            {s.questions.map((q, i) => (
              <li key={i} className="flex gap-2.5">
                {q.is_correct
                  ? <CheckCircle2 aria-label="Right" className="w-4 h-4 mt-0.5 shrink-0 text-emerald-300" />
                  : <XCircle aria-label="Wrong" className="w-4 h-4 mt-0.5 shrink-0 text-red-300" />}
                <div className="min-w-0 flex-1 space-y-1">
                  <QuestionText className="text-sm text-on-surface">{q.question}</QuestionText>
                  <p className="text-xs text-on-surface-variant">
                    Your answer: {q.your_answer ? <OptionText>{q.your_answer}</OptionText> : "I don't know"}
                  </p>
                  {!q.is_correct && q.correct_answer && (
                    <p className="text-xs text-emerald-300">Right answer: <OptionText>{q.correct_answer}</OptionText></p>
                  )}
                </div>
              </li>
            ))}
          </ol>
          <LessonNames title="Taken off your plan" items={s.removed_lessons} />
          <LessonNames title="On your plan" items={s.kept_lessons} />
        </div>
      </details>
    </li>
  )
}

function LessonNames({ title, items }: { title: string; items: { id: string; title: string }[] }) {
  if (items.length === 0) return null
  return (
    <div>
      <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-on-surface-variant">{title}</p>
      <ul className="space-y-1">
        {items.map((l) => (
          <li key={l.id}><Link href={`/learn/lessons/${l.id}`} className="text-sm text-on-surface hover:text-primary hover:underline">{l.title}</Link></li>
        ))}
      </ul>
    </div>
  )
}
