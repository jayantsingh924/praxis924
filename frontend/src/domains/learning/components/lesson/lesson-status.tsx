/*
 * Praxis924 — where a learner stands at the end of the reading: reading and quiz are two separate things.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import { CheckCircle2, Circle } from "lucide-react"
import { stateAtLeast, type LessonState } from "../../api/progress-service"

function Row({ name, done, text }: { name: string; done: boolean; text: string }) {
  const Icon = done ? CheckCircle2 : Circle
  return (
    <div className="flex items-center gap-2 text-sm">
      <Icon aria-hidden="true" className={`h-4 w-4 shrink-0 ${done ? "text-emerald-400" : "text-on-surface-variant"}`} />
      <dt className="font-semibold text-on-surface">{name}</dt>
      <dd className="text-on-surface-variant">{text}</dd>
    </div>
  )
}

/** Only what the server says. Quick recall answers are in neither line. */
export function LessonStatus({ state }: { state: LessonState }) {
  const { reading_finished: read, gradeable_total: total, gradeable_attempted: answered } = state.facts
  const quizDone = stateAtLeast(state.state, "quiz_done")
  return (
    <dl aria-label="Your progress in this lesson" className="flex flex-col gap-2 sm:flex-row sm:gap-8">
      <Row name="Reading" done={read} text={read ? "Finished" : "Not marked as finished"} />
      {total > 0 && (
        <Row name="Quiz" done={quizDone} text={quizDone ? "Complete" : answered ? `${answered} of ${total} answered` : "Not started"} />
      )}
    </dl>
  )
}
