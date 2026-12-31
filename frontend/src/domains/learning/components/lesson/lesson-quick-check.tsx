/*
 * Praxis924 — the Quick recall: the lesson's one or two small questions, in the page after the reading.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * It replaced a popup (owner, 2026-12-30): opening and closing a layer was one more thing to do.
 * Skipping is still free. An answer is kept apart from the quiz: no score, no completion.
 */
import { LucyFace } from "@/domains/mentor/components/lucy-face"
import { CHECKPOINT } from "@/domains/mentor/lib/lucy-voice"
import type { Exercise } from "@/domains/curriculum/types"
import type { PriorAttempt } from "../../api/progress-service"
import { ExerciseItem } from "../exercise-item"

const checkId = (index: number) => `quick-check-${index}`

export const showCheck = (index: number) =>
  document.getElementById(checkId(index))?.scrollIntoView({ block: "start" })

export function LessonQuickCheck({
  lessonId, questions, priors, onAnswered, onRecorded,
}: {
  lessonId: string
  /** Chosen by the server's lesson state, never here. */
  questions: Exercise[]
  priors: Record<string, PriorAttempt>
  onAnswered: (exerciseId: string, correct: boolean) => void
  onRecorded: () => void
}) {
  return (
    <section aria-label={CHECKPOINT.title} className="border-t border-[#3a4a40]/30 pt-8">
      <h2 className="text-xl font-bold text-on-surface sm:text-2xl">{CHECKPOINT.title}</h2>
      <p className="mt-2 flex items-start gap-1.5 text-on-surface-variant">
        <LucyFace size="xs" className="mt-0.5" /> <span>{CHECKPOINT.lead}</span>
      </p>
      <div className="mt-5 space-y-5">
        {questions.map((ex, i) => (
          <div key={ex.id} id={checkId(i)} className="scroll-mt-20">
            <ExerciseItem
              recall
              ex={ex}
              index={i + 1}
              lessonId={lessonId}
              onAnswered={onAnswered}
              onRecorded={onRecorded}
              prior={priors[ex.id] ?? null}
              stagger={false}
              // Back to this question, not to the top of the lesson.
              askLucyReturn={`&from=lesson&checkpoint=${i}`}
            />
          </div>
        ))}
      </div>
    </section>
  )
}
