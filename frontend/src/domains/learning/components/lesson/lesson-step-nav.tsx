/*
 * Praxis924 — the lesson's screen switcher: five links, and "3/5 Learn" on a phone.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { Check } from "lucide-react"
import type { MouseEvent, ReactNode } from "react"
import { LESSON_STEPS, lessonStepHref, stepIndex, type LessonScreen, type LessonStep } from "../../lib/lesson-steps"

/** A real link (new tab, copy address), but an ordinary click only swaps the screen. */
export function StepLink({
  lessonId, to, onGo, children, ...rest
}: {
  lessonId: string
  to: LessonScreen
  onGo: (to: LessonScreen) => void
  children: ReactNode
} & Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, "href" | "onClick">) {
  const onClick = (e: MouseEvent) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    onGo(to)
  }
  return <a href={lessonStepHref(lessonId, to)} onClick={onClick} {...rest}>{children}</a>
}

export function LessonStepNav({
  lessonId, view, visited, completed, onGo,
}: {
  lessonId: string
  view: LessonScreen
  /** Opened in this browser. Says nothing about whether the work there was done. */
  visited: (step: LessonStep) => boolean
  /** Done, by the server's record. Start, Warm-up and Interview have nothing to complete. */
  completed: (step: LessonStep) => boolean
  onGo: (to: LessonScreen) => void
}) {
  const at = stepIndex(view)
  return (
    <nav aria-label="Lesson steps">
      <p className="sm:hidden mb-1 text-sm font-bold text-on-surface">
        {at < 0 ? "Revision" : `${at + 1}/${LESSON_STEPS.length} ${LESSON_STEPS[at].label}`}
      </p>
      <ol className="flex gap-1.5">
        {LESSON_STEPS.map((s, i) => {
          const current = i === at
          const done = completed(s.key)
          return (
            <li key={s.key} className="flex-1 min-w-0">
              <StepLink
                lessonId={lessonId}
                to={s.key}
                onGo={onGo}
                aria-label={s.label}
                aria-current={current ? "step" : undefined}
                title={done ? "Completed" : visited(s.key) ? "Visited" : "Not visited"}
                className="group flex min-h-11 flex-col gap-1.5 rounded-lg pt-3"
              >
                <span className={`rounded-full transition-colors ${current ? "h-2" : "h-1.5"} ${
                  current ? "bg-primary" : done ? "bg-primary/70" : visited(s.key) ? "bg-primary/25" : "bg-[#233029] group-hover:bg-[#3a4a40]"
                }`} />
                <span className={`hidden sm:flex items-center gap-1 text-xs ${
                  current ? "font-bold text-primary" : "font-medium text-on-surface-variant group-hover:text-on-surface"
                }`}>
                  {i + 1}. {s.label}
                  {done && <Check className="w-3.5 h-3.5 text-emerald-300" aria-hidden="true" />}
                </span>
              </StepLink>
            </li>
          )
        })}
      </ol>
      {(at < 0 || view === "start" || view === "learn") && (
        <StepLink
          lessonId={lessonId}
          to={at < 0 ? "start" : "all"}
          onGo={onGo}
          className="inline-flex min-h-11 items-center text-xs text-on-surface-variant hover:text-primary hover:underline"
        >
          {at < 0 ? "Back to learning, one step at a time" : "Revising? See the whole lesson on one page"}
        </StepLink>
      )}
    </nav>
  )
}
