/*
 * Praxis924 — which screens of a lesson were opened, and which parts were read to the end.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import type { LearnPart, LessonScreen } from "../lib/lesson-steps"

/** `quiz` was opened; `read/example` was left through its Next button. */
export type LessonMark = LessonScreen | `read/${LearnPart}`

/** Kept in this browser only: a reading aid, never evidence. What counts as progress is the
 *  server's lesson state. */
export function useLessonVisits(lessonId: string, opened: LessonScreen) {
  const key = `praxis924:visits:${lessonId}`
  const [marks, setMarks] = useState<Set<string>>(new Set())

  const add = useCallback((more: LessonMark[]) => {
    let saved: string[] = []
    try { saved = JSON.parse(localStorage.getItem(key) ?? "[]") } catch { /* storage is off or unreadable */ }
    const next = new Set([...(Array.isArray(saved) ? saved : []), ...more])
    try { localStorage.setItem(key, JSON.stringify(Array.from(next))) } catch { /* storage is off: this visit only */ }
    setMarks((now) => new Set([...Array.from(now), ...Array.from(next)]))
  }, [key])

  useEffect(() => { add([opened]) }, [add, opened])

  return { marks, add }
}
