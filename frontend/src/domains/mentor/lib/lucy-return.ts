/*
 * Praxis924 — where Lucy sends the learner back to (dogfood D10).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Every "Ask Lucy" entry point passed context INTO the chat (`?lesson_id=`,
 * `&exercise_attempt_id=`) and nothing carried the learner back out. A grep for
 * `from=` / `returnTo=` / `backTo=` across the frontend returned zero matches: chat
 * was a one-way door from the lesson, the quiz and the finish layer alike. The owner
 * called it the biggest issue in the beta review.
 *
 * TWO SOURCES, and they are deliberately not equal:
 *
 *   1. An explicit `from` — the caller KNOWS where the learner was, so it says so.
 *      Only a closed vocabulary is accepted; an unknown value is ignored rather than
 *      trusted, because this value ends up in a link.
 *   2. Inference from the session's own `lesson_id` — used when the explicit origin is
 *      gone (a refresh, or a session reopened from the list days later).
 *
 * The LABEL tells the truth about which one it is. "Return to lesson" claims the
 * learner came from there; we only say that when a caller told us. Inference gets
 * "Open this lesson", which claims nothing about history. Saying "Return to" after a
 * refresh would be the same class of lie as inferring that someone read a page.
 */

/** Callers that know where the learner was. Closed on purpose — see the header. */
export type LucyOrigin = "lesson" | "practice"

export interface LucyReturn {
  href: string
  label: string
}

/** Narrow an untrusted query-string value to the closed vocabulary. */
export function parseOrigin(raw: string | null | undefined): LucyOrigin | null {
  return raw === "lesson" || raw === "practice" ? raw : null
}

/**
 * The return control for this chat, or null when there is nowhere specific to go.
 *
 * `null` is a real answer, not a fallback failure: a general chat opened from the
 * launcher has no originating context, and the app's own nav already covers "get me
 * out of here". Inventing a destination there would be guessing.
 */
export function lucyReturn(
  origin: LucyOrigin | null,
  originLessonId: string | null | undefined,
  sessionLessonId: string | null | undefined,
  /** Index of the in-lesson checkpoint the learner was answering, if any. */
  checkpoint?: number | null,
  /** The lesson block the learner was asking about, if any. */
  block?: string | null,
): LucyReturn | null {
  if (origin === "practice" && originLessonId) {
    return { href: `/learn/lessons/${originLessonId}?step=quiz`, label: "Return to the quiz" }
  }
  if (origin === "lesson" && originLessonId) {
    if (block) return { href: `/learn/lessons/${originLessonId}?step=learn&block=${block}`, label: "Back to where you were" }
    // Back to the exact checkpoint they were answering, not the top of the article.
    // Asking Lucy mid-question and being returned to paragraph one means finding your
    // place again — which is the disconnection D10 exists to remove (found in real
    // use, 2026-08-07).
    const at = typeof checkpoint === "number" && checkpoint >= 0 ? `?step=learn&checkpoint=${checkpoint}` : ""
    return {
      href: `/learn/lessons/${originLessonId}${at}`,
      label: at ? "Back to the question" : "Return to lesson",
    }
  }
  // No explicit origin: the session still knows which lesson it is grounded in, which
  // is worth offering — but as an invitation, never as a claim about where they were.
  if (sessionLessonId) {
    return { href: `/learn/lessons/${sessionLessonId}`, label: "Open this lesson" }
  }
  return null
}
