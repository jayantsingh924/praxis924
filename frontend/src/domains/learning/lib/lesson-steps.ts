/*
 * Praxis924 — the five screens of a lesson, and how to link to one of them.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import type { LessonSection } from "@/domains/curriculum/types"
import type { JourneyAct } from "../api/journey-service"

export type LessonStep = "start" | "warmup" | "learn" | "quiz" | "interview"
/** "all" is Revision mode: the whole lesson on one page. It is not one of the five. */
export type LessonScreen = LessonStep | "all"

export const LESSON_STEPS: { key: LessonStep; label: string }[] = [
  { key: "start", label: "Start" },
  { key: "warmup", label: "Warm-up" },
  { key: "learn", label: "Learn" },
  { key: "quiz", label: "Quiz" },
  { key: "interview", label: "Interview" },
]

export const stepIndex = (view: LessonScreen) => LESSON_STEPS.findIndex((s) => s.key === view)

export function parseLessonScreen(raw: string | null): LessonScreen {
  return raw === "all" || LESSON_STEPS.some((s) => s.key === raw) ? (raw as LessonScreen) : "start"
}

export function lessonStepHref(lessonId: string, view: LessonScreen): string {
  return `/learn/lessons/${lessonId}${view === "start" ? "" : `?step=${view}`}`
}

/** The coding challenges. A bare /practice/<id> is an old quiz link and redirects to the quiz screen. */
export const challengesHref = (lessonId: string) => `/practice/${lessonId}?tab=challenge`

/** The screen an act happens on. The Journey Authority picks the act; this only says where it is. */
export function stepForAct(act: JourneyAct | undefined): LessonStep | null {
  switch (act) {
    case "read_lesson":
    case "finish_reading":
    case "take_checkpoint":
      return "learn"
    case "take_quiz":
    case "review_answers":
      return "quiz"
    case undefined:
      return null
    default:
      return "interview"
  }
}

export type LearnPart = "understand" | "example" | "remember"
export const LEARN_PART_LABELS: Record<LearnPart, string> = {
  understand: "Understand", example: "Example", remember: "Remember",
}

/** The heading of each part, one line on what it is for, and, where it helps, what the next part asks. */
export const LEARN_PART_INTROS: Record<LearnPart, { title: string; hint: string; then?: string }> = {
  understand: { title: "Understand the concept", hint: "What it is and why it matters, step by step." },
  example: { title: "See a practical example", hint: "The same idea, now in use.",
    then: "You have seen it work. Next, go over the points worth remembering, then check yourself." },
  remember: { title: "Remember the important points", hint: "What to take with you from this lesson." },
}

const WORDS_PER_MINUTE = 200
/** Markdown syntax is counted as words, which is close enough for an estimate. */
export function readMinutes(texts: (string | null | undefined)[]): number {
  const words = texts.map((t) => t || "").join(" ").trim().split(/\s+/).filter(Boolean).length
  return Math.max(1, Math.round(words / WORDS_PER_MINUTE))
}

const PART_OF_SECTION: Record<string, LearnPart> = {
  main_explanation: "understand",
  practical_explanation: "example",
  key_principles: "remember",
  summary: "remember",
}

/** The parts of the Learn screen. A part with no section is left out, and a section type this file has
 *  never heard of goes to the last part, so no lesson text can silently disappear. */
export function learnParts(sections: LessonSection[]): { key: LearnPart; sections: LessonSection[] }[] {
  return (["understand", "example", "remember"] as const)
    .map((key) => ({ key, sections: sections.filter((s) => (PART_OF_SECTION[s.section_type] ?? "remember") === key) }))
    .filter((p) => p.sections.length > 0)
}
