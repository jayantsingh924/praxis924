/*
 * Praxis924 — screen 2 of a lesson: what the learner thinks they know before reading.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"

const LEVELS = ["Not at all", "A little", "Well"]

/** Kept in this browser only. It never reaches a score, mastery, XP or a streak. */
export function LessonWarmup({ lessonId }: { lessonId: string }) {
  const key = `praxis924:warmup:${lessonId}`
  const [answer, setAnswer] = useState<{ level: string | null; note: string }>({ level: null, note: "" })

  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(key) ?? "null")
      if (saved) setAnswer({ level: saved.level ?? null, note: saved.note ?? "" })
    } catch { /* storage is off or unreadable: start empty */ }
  }, [key])

  const save = (next: typeof answer) => {
    setAnswer(next)
    try { localStorage.setItem(key, JSON.stringify(next)) } catch { /* storage is off: keep it on screen */ }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-on-surface">What do you know already?</h2>
        <p className="mt-1 text-sm text-on-surface-variant">
          A minute of recall makes the lesson easier to follow. This is not marked or counted, and it stays on this device.
        </p>
      </div>
      <fieldset>
        <legend className="mb-2 text-sm font-semibold text-on-surface">How well do you know this topic?</legend>
        <div className="grid gap-2 sm:grid-cols-3">
          {LEVELS.map((level) => (
            <label key={level} className="flex min-h-11 cursor-pointer items-center gap-2.5 rounded-xl border border-[#3a4a40]/40 px-4 text-sm text-on-surface hover:border-primary/40 has-[:checked]:border-primary/60 has-[:checked]:bg-primary/10">
              <input
                type="radio"
                name="warmup-level"
                checked={answer.level === level}
                onChange={() => save({ ...answer, level })}
                className="accent-[#10e0a0]"
              />
              {level}
            </label>
          ))}
        </div>
      </fieldset>
      <label className="block">
        <span className="mb-2 block text-sm font-semibold text-on-surface">What comes to mind? (optional)</span>
        <textarea
          value={answer.note}
          onChange={(e) => save({ ...answer, note: e.target.value })}
          rows={4}
          maxLength={2000}
          placeholder="Even a guess helps"
          className="w-full rounded-xl border border-[#3a4a40]/40 bg-[#0f1714] px-4 py-3 text-base text-on-surface placeholder:text-on-surface-variant/60 focus:outline-none focus:ring-2 focus:ring-primary/40"
        />
      </label>
    </div>
  )
}
