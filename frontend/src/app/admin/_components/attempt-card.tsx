/*
 * Praxis924 — admin: one exercise attempt, rendered.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Shared by the learner page (latest attempts) and the per-lesson drill-down, so an
 * attempt looks the same wherever an admin meets it. Lives in admin/_components/
 * alongside DomainBreadcrumb and DomainPicker, the existing shared admin pieces.
 */
"use client"

import { useState } from "react"
import Link from "next/link"
import { Check, ChevronDown, FileQuestion, Lightbulb, Timer, X } from "lucide-react"
import type { AttemptRecord } from "../../../services/admin-users-service"
import { formatDurationMs, parseUtc } from "../../../utils/date"

export function AttemptCard({
  attempt,
  /** Show which lesson this came from — off on the per-lesson page, where it's implied. */
  showLesson = false,
  /** Show which learner this came from — only passed by the platform-wide recent-attempts
   * page (admin-learning-kpi-drilldowns); the existing per-learner usages omit it, since the
   * learner is already implied by the page they're on, and get no visual change. Rendered as
   * a link to `learnerHref` when given, with its own stopPropagation so clicking the name
   * navigates instead of toggling the card open (the card's own click target is the whole
   * header button). */
  learnerName,
  learnerHref,
  defaultOpen = false,
}: {
  attempt: AttemptRecord
  showLesson?: boolean
  learnerName?: string
  learnerHref?: string
  defaultOpen?: boolean
}) {
  const [open, setOpen] = useState(defaultOpen)
  const a = attempt

  return (
    <div className="bg-[#18221d]/60">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-[#20302a]/50 transition-colors"
      >
        {a.is_correct ? (
          <Check className="w-4 h-4 text-emerald-400 shrink-0" />
        ) : (
          <X className="w-4 h-4 text-red-400 shrink-0" />
        )}

        <div className="flex-1 min-w-0">
          {/* The question, or an honest placeholder. `snapshot_available: false` is a
              permanent state for older attempts — never substitute today's content. */}
          <div className={`text-sm truncate ${a.snapshot_available ? "text-on-surface" : "text-on-surface-variant/60 italic"}`}>
            {a.question}
          </div>
          <div className="text-xs text-on-surface-variant flex flex-wrap items-center gap-x-2 gap-y-0.5">
            <span>{parseUtc(a.created_at).toLocaleString()}</span>
            {learnerName && (
              <span>
                ·{" "}
                {learnerHref ? (
                  <Link
                    href={learnerHref}
                    onClick={(e) => e.stopPropagation()}
                    className="hover:text-on-surface hover:underline"
                  >
                    {learnerName}
                  </Link>
                ) : (
                  learnerName
                )}
              </span>
            )}
            {showLesson && a.lesson_title && <span>· {a.lesson_title}</span>}
            {/* Both nullable and expected to be null on older rows — render only when present
                rather than printing "0s"/"0 hints", which would be a fabricated measurement. */}
            {a.duration_ms != null && (
              <span className="inline-flex items-center gap-1">
                · <Timer className="w-3 h-3" /> {formatDurationMs(a.duration_ms)}
              </span>
            )}
            {a.hint_count != null && a.hint_count > 0 && (
              <span className="inline-flex items-center gap-1">
                · <Lightbulb className="w-3 h-3" /> {a.hint_count} hint{a.hint_count === 1 ? "" : "s"}
              </span>
            )}
          </div>
        </div>

        <ChevronDown
          className={`w-4 h-4 text-on-surface-variant shrink-0 transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>

      {open && (
        <div className="px-4 pb-4 pt-1 space-y-3 border-t border-[#3a4a40]/10">
          {!a.snapshot_available ? (
            <div className="flex items-start gap-2 rounded-lg bg-amber-500/5 border border-amber-500/20 px-3 py-2.5 text-xs text-amber-200/80">
              <FileQuestion className="w-4 h-4 shrink-0 mt-px" />
              <span>
                No snapshot was stored for this attempt, so the exact question cannot be shown.
                The learner&apos;s answer below is still their real answer — it is only the
                wording of the question that is unrecoverable.
              </span>
            </div>
          ) : (
            a.objective && (
              <Field label="Objective">
                <span className="text-on-surface-variant">{a.objective}</span>
              </Field>
            )
          )}

          {a.options && (
            <Field label="Options shown">
              <span className="text-on-surface-variant whitespace-pre-wrap break-words">{a.options}</span>
            </Field>
          )}

          <div className="grid sm:grid-cols-2 gap-3">
            <Field label="Their answer">
              <span className={a.is_correct ? "text-emerald-300" : "text-red-300"}>
                {a.answer ?? <span className="text-on-surface-variant/50 italic">no answer recorded</span>}
              </span>
            </Field>
            <Field label="Correct answer">
              {a.correct_answer ? (
                <span className="text-on-surface">{a.correct_answer}</span>
              ) : (
                <span className="text-on-surface-variant/50 italic">unavailable</span>
              )}
            </Field>
          </div>

          {a.solution && (
            <Field label="Explanation">
              <span className="text-on-surface-variant whitespace-pre-wrap break-words">{a.solution}</span>
            </Field>
          )}
        </div>
      )}
    </div>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="text-xs">
      <div className="uppercase tracking-wider text-on-surface-variant/50 mb-1">{label}</div>
      <div className="text-[13px] leading-relaxed">{children}</div>
    </div>
  )
}

export default AttemptCard
