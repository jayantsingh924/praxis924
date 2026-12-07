/*
 * Praxis924 — EN | हिंदी learner language toggle.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Presentation-only (CLAUDE.md language feature): flips `preferred_language` on
 * the profile, which content endpoints and Lucy read to pick a text variant. It
 * never touches progress/mastery/planner state, so there is deliberately no
 * confirmation dialog.
 *
 * TWO behaviours make this feel instant, and both are deliberate:
 *
 *  1. **Optimistic** — the pill slides the moment you click, before the PATCH
 *     resolves. A language switch is a presentation preference; making the
 *     learner watch a spinner to change how a page is worded reads as though
 *     something risky is happening. On failure it rolls back visibly.
 *  2. **Content follows without a reload** — consumers subscribe to
 *     `useLanguage()` and include it in their fetch dependencies, so the lesson
 *     re-fetches the moment this changes. Before that, the toggle updated the
 *     profile but every already-fetched page kept its old text until a manual
 *     refresh, which made the feature look broken.
 */
"use client"

import { useEffect, useState } from "react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { authService } from "../api/auth-service"
import type { LanguageCode } from "@/shared/lib/i18n"

const OPTIONS: { value: LanguageCode; label: string; aria: string }[] = [
  { value: "en", label: "EN", aria: "English" },
  { value: "hi", label: "हिंदी", aria: "Hindi" },
]

export function LanguageToggle({ className = "" }: { className?: string }) {
  const user = useAuthStore((s) => s.user)
  const setUser = useAuthStore((s) => s.setUser)
  const stored: LanguageCode = user?.preferred_language === "hi" ? "hi" : "en"

  // Optimistic value: what the pill shows RIGHT NOW. Null = "trust the store".
  const [optimistic, setOptimistic] = useState<LanguageCode | null>(null)
  const [failed, setFailed] = useState(false)
  const current = optimistic ?? stored

  // Once the store catches up with the optimistic value, drop the override so
  // the store stays the single source of truth (e.g. a profile refetch, or the
  // language being changed from another surface, must still win here).
  useEffect(() => {
    if (optimistic !== null && stored === optimistic) setOptimistic(null)
  }, [stored, optimistic])

  const setLanguage = async (lang: LanguageCode) => {
    if (lang === current) return
    setOptimistic(lang)
    setFailed(false)
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.updateProfile({ preferred_language: lang })
      setUser(updated, epoch)
    } catch {
      // Roll back visibly rather than silently stranding the learner on a
      // language the server never accepted.
      setOptimistic(null)
      setFailed(true)
      setTimeout(() => setFailed(false), 2000)
    }
  }

  const activeIndex = OPTIONS.findIndex((o) => o.value === current)

  return (
    <div
      role="group"
      aria-label="Learning language"
      title={failed ? "Couldn't change language — try again" : "Change learning language"}
      className={`relative grid grid-cols-2 items-center rounded-lg border p-0.5 text-xs font-semibold select-none transition-colors ${
        failed ? "border-red-500/50" : "border-[#3a4a40]/30"
      } bg-[#18221d] ${className}`}
    >
      {/* Sliding pill. `motion-reduce:transition-none` so the swap is instant for
          anyone who asked the OS for less motion. */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute inset-y-0.5 left-0.5 w-[calc(50%-2px)] rounded-md bg-primary transition-transform duration-300 ease-out motion-reduce:transition-none"
        style={{ transform: `translateX(${activeIndex * 100}%)` }}
      />
      {OPTIONS.map((opt) => {
        const active = current === opt.value
        return (
          <button
            key={opt.value}
            type="button"
            onClick={() => setLanguage(opt.value)}
            aria-pressed={active}
            aria-label={opt.aria}
            className={`relative z-10 px-2.5 py-1 rounded-md transition-colors duration-200 active:scale-95 ${
              active ? "text-[#04261b]" : "text-on-surface-variant hover:text-on-surface"
            }`}
          >
            {opt.label}
          </button>
        )
      })}
    </div>
  )
}
