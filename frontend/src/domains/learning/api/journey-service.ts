/*
 * Praxis924 — the Journey Authority's answer, client-side (contract 2026-08-02).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * THE INVARIANT THIS FILE EXISTS TO ENFORCE (owner, 2026-08-02):
 *
 *   Every surface may decide HOW to render the act. No surface may decide the act.
 *
 * So there is no client-side derivation here — no `if (quizDone) …`, no fallback, no
 * "just in case" branch. The act arrives on the payload the surface already fetches
 * (`LessonState.next_action` scoped, `ResumeState.next_action` global) and screens do
 * exactly one thing with it: compare it to their own controls.
 *
 * The audit this came from found six screens each inventing an answer. A fallback here
 * would be the seventh, and it would be the one nobody notices for six months.
 */

import { challengesHref, lessonStepHref } from "../lib/lesson-steps"

/** Closed vocabulary (contract D3). Mirrors backend `journey_authority.ACTS` verbatim. */
export type JourneyAct =
  | "read_lesson"
  | "finish_reading"
  | "take_checkpoint"
  | "take_quiz"
  | "review_answers"
  | "continue_practice"
  | "next_lesson"
  | "next_path"
  | "review_due"
  | "start_track"
  | "all_caught_up"
  /** Onboarding is done but the goal has no lesson Praxis can teach yet (D5, 2026-12-20). */
  | "empty_journey"

/** Rule certainty (A2) — NOT model confidence, and deliberately not named `confidence`,
 *  which already means mastery-evidence strength on `LessonState`. */
export type JourneyCertainty = "certain" | "competing" | "assumed"

export interface NextAction {
  act: JourneyAct
  /** Where the act happens. Null only for journey-level acts with no lesson. */
  lesson_id: string | null
  /** A CODE, never a sentence (A1). The Observation Engine renders the human line. */
  reason_code: string
  certainty: JourneyCertainty
}

/**
 * D4, the whole rule, in one function:
 *
 *   The control matching the primary act renders primary. Every other control renders
 *   quiet — and stays clickable.
 *
 * That is what makes "guided default + escape" mechanical instead of a hierarchy each
 * screen holds in its head. A new button either matches the act or it is quiet; nobody
 * has to remember an order.
 *
 * Returns false when the act is unknown — a surface must never promote itself on a
 * missing answer, because the failure mode of guessing is exactly the bug being fixed.
 */
export function isPrimary(action: NextAction | null | undefined, control: JourneyAct): boolean {
  return action?.act === control
}

/**
 * Marks the control that IS the primary act, so D4 stops being a claim and becomes a
 * measurable property: on any screen, `document.querySelectorAll('[data-journey-primary]')`
 * must return at most one element.
 *
 * This exists because a screenshot proves nothing about the next release. Asserting on
 * CSS classes would couple the acceptance proof to styling and break on the first
 * redesign; a marker derived from the SAME boolean that drives the styling cannot drift
 * from it — pass `isPrimary(...)` straight through and the two can never disagree.
 *
 *   const loud = isPrimary(action, "take_quiz")
 *   <a className={loud ? … : …} {...mark(loud)}>
 *
 * It is a test seam, not a feature: it renders no pixels and changes no behaviour.
 */
export function mark(on: boolean, act?: JourneyAct): Record<string, string> {
  if (!on) return {}
  // The act NAME rides along (slice 3): a freshness test has to compare what the screen
  // is showing against what the Authority said, and comparing CTA strings would couple
  // the proof to copy — the Voice Guide could change the words without changing the act.
  return act ? { "data-journey-primary": "", "data-journey-act": act } : { "data-journey-primary": "" }
}

/**
 * Acts that happen INSIDE the lesson the learner is already on, as opposed to acts that
 * move them somewhere else.
 *
 * This is a rendering classification, not a decision — the act is already chosen, and
 * this only groups acts for layout (e.g. a card that says "where you stopped" must not
 * also say "why this lesson", because on an in-lesson act both sentences say the same
 * thing). It lives here so six screens do not each invent the same grouping, which is
 * the failure mode this whole arc exists to retire.
 */
const IN_LESSON: readonly JourneyAct[] = [
  "read_lesson", "finish_reading", "take_checkpoint", "take_quiz", "review_answers", "continue_practice",
]

export function isInLesson(action: NextAction | null | undefined): boolean {
  return !!action && IN_LESSON.includes(action.act)
}

/**
 * Which dashboard card shape renders each act.
 *
 * `Record<JourneyAct, …>` on purpose: this is a COMPILE-TIME guarantee that every act the
 * Authority can return has somewhere to appear. Adding an act to the vocabulary without
 * adding it here is a type error, not a blank screen.
 *
 * That is exactly the bug this exists to prevent. The dashboard used to read
 * `all_caught_up ? … : current_lesson ? … : null`, so a `start_track` learner — one who
 * has not chosen a track yet, which the onboarding rulings make a SUPPORTED state — got
 * `null`: nothing at all where the primary action belongs. A runtime test would have
 * caught that one act; the compiler catches the next one too.
 */
export type DashboardCard = "continue" | "caught_up" | "start_track" | "empty_journey"

export const DASHBOARD_CARD: Record<JourneyAct, DashboardCard> = {
  // Acts that point at a lesson — the Continue card.
  read_lesson: "continue",
  finish_reading: "continue",
  take_checkpoint: "continue",
  take_quiz: "continue",
  review_answers: "continue",
  continue_practice: "continue",
  next_lesson: "continue",
  next_path: "continue",
  review_due: "continue",
  // The learner has no track yet. Not an error, not "caught up" — a beginning.
  start_track: "start_track",
  // Terminal: nothing due. It still gets a card; silence would read as breakage.
  all_caught_up: "caught_up",
  // Ready, but the goal has no lesson yet. NOT "caught up" (nothing was finished) and NOT
  // `start_track` (that sent ready learners back to onboarding, which sent them back here).
  empty_journey: "empty_journey",
}

/**
 * Dashboard IA contract D4 — every JourneyAct has exactly one canonical primary control.
 *
 * `href` is the deterministic destination (no random library explore):
 *   lesson → /learn/lessons/{id} · quiz → its Quiz screen · practice → its coding challenges
 *   onboarding → /onboarding · roadmap → /roadmap · goal → /goal
 * Only `start_track` may go to /onboarding: onboarding is the place to finish onboarding,
 * never a fallback for "nothing to offer" (that loop is F1 of the 2026-12-20 audit).
 * Terminal `all_caught_up` → Roadmap (structural home), never `/learn`.
 * `next_path` / `review_due` are separate acts on the continue card — Authority
 * already prefers them over `all_caught_up`, so the caught-up card only fires when
 * nothing is due.
 */
export type DashboardPrimaryHref = "lesson" | "quiz" | "practice" | "onboarding" | "roadmap" | "goal"

export type DashboardPrimary = {
  card: DashboardCard
  primary: true
  href: DashboardPrimaryHref
}

export const DASHBOARD_PRIMARY: Record<JourneyAct, DashboardPrimary> = {
  read_lesson: { card: "continue", primary: true, href: "lesson" },
  finish_reading: { card: "continue", primary: true, href: "lesson" },
  // The checkpoint lives on the lesson page, between reading and the quiz (R9).
  take_checkpoint: { card: "continue", primary: true, href: "lesson" },
  take_quiz: { card: "continue", primary: true, href: "quiz" },
  review_answers: { card: "continue", primary: true, href: "quiz" },
  continue_practice: { card: "continue", primary: true, href: "practice" },
  next_lesson: { card: "continue", primary: true, href: "lesson" },
  next_path: { card: "continue", primary: true, href: "lesson" },
  review_due: { card: "continue", primary: true, href: "lesson" },
  start_track: { card: "start_track", primary: true, href: "onboarding" },
  all_caught_up: { card: "caught_up", primary: true, href: "roadmap" },
  empty_journey: { card: "empty_journey", primary: true, href: "goal" },
}

/** Resolve the single primary href for an act. Lesson-scoped acts need `lessonId`. */
export function dashboardPrimaryHref(act: JourneyAct, lessonId: string | null | undefined): string {
  switch (DASHBOARD_PRIMARY[act].href) {
    case "onboarding":
      return "/onboarding"
    case "roadmap":
      return "/journey"
    case "goal":
      return "/goal"
    case "quiz":
      return lessonId ? lessonStepHref(lessonId, "quiz") : "/journey"
    case "practice":
      return lessonId ? challengesHref(lessonId) : "/journey"
    case "lesson":
      return lessonId ? `/learn/lessons/${lessonId}` : "/journey"
  }
}
