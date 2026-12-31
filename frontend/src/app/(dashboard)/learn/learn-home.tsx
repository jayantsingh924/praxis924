/*
 * Praxis924 — learner: Library home (technologies), the interactive half of ./page.tsx.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Boxes, ChevronRight, Loader2, Sparkles, PlayCircle } from "lucide-react"
import Link from "next/link"
import { contentService } from "@/domains/curriculum/api/content-service"
import { learnerService, ResumeState } from "@/domains/learning/api/learner-service"
import type { Technology } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { JOURNEY_ACTS } from "@/domains/mentor/lib/lucy-voice"
import { LucyCompactCard } from "@/domains/mentor/components/lucy-compact-card"

export default function LearnHome({ initialItems }: { initialItems: Technology[] | null }) {
  const router = useRouter()
  const [items, setItems] = useState<Technology[]>(initialItems ?? [])
  const [loading, setLoading] = useState(!initialItems)
  const [error, setError] = useState<string | null>(null)
  const user = useAuthStore((state) => state.user)
  const [resume, setResume] = useState<ResumeState | null>(null)

  // useAuthStore reads localStorage synchronously at store-creation time, so
  // the server always renders as a guest while the client's first paint
  // already knows the real auth state — a hydration mismatch (React #418)
  // for this banner. Gating it behind `mounted` keeps the first paint
  // identical everywhere; it appears a moment later as a normal update.
  const [mounted, setMounted] = useState(false)
  useEffect(() => {
    setMounted(true)
  }, [])

  // The SERVER decides where the learner resumes (ADR 0021: the canonical Resume object) —
  // cross-device, one source. The old device-local localStorage mechanism is deleted.
  useEffect(() => {
    if (!user) return
    learnerService.getResume().then(setResume).catch(() => setResume(null))
  }, [user])

  useEffect(() => {
    if (initialItems) return
    contentService
      .listTechnologies()
      .then(setItems)
      .catch((e) => setError(extractError(e, "Failed to load")))
      .finally(() => setLoading(false))
  }, [initialItems])

  return (
    <div className="space-y-6">
      {/* S4-2: the mentor's thread follows the learner here (compact — the lesson
          viewer itself carries the richer S2 surface). */}
      <LucyCompactCard surface="learn" />

      {/* Guest banner */}
      {mounted && !user && (
        <div className="flex items-center justify-between gap-4 rounded-xl bg-primary/8 border border-primary/20 px-5 py-4">
          <div className="flex items-center gap-3 min-w-0">
            <Sparkles className="w-4 h-4 text-primary flex-shrink-0" />
            <p className="text-sm text-on-surface-variant">
              <span className="font-semibold text-on-surface">Browsing as guest.</span>
              {" "}Sign up free to save progress, run mock interviews, and unlock the AI tutor.
            </p>
          </div>
          <Link href="/register" className="flex-shrink-0 bg-primary text-on-primary px-4 py-2 rounded-lg text-xs font-bold hover:brightness-110 transition-all">
            Sign up free
          </Link>
        </div>
      )}

      {/* Resume shortcut — the canonical server Resume (cross-device, ADR 0021). */}
      {mounted && resume?.current_lesson && (
        <button
          onClick={() => router.push(`/learn/lessons/${resume.current_lesson!.lesson.id}`)}
          className="w-full flex items-center justify-between gap-4 rounded-xl bg-[#18221d] border border-[#3a4a40]/20 px-5 py-4 hover:border-primary/40 hover:bg-[#1d2a23] transition-all text-left group"
        >
          <div className="flex items-center gap-3 min-w-0">
            <PlayCircle className="w-5 h-5 text-primary flex-shrink-0" />
            <p className="text-sm min-w-0 truncate">
              {/* The act names itself; the three-way `resume_reason` ternary that used
                  to live here is DELETED. It could not tell "still reading" from "the
                  quiz is pending" — both were `continue_lesson`. */}
              <span className="text-on-surface-variant">
                {JOURNEY_ACTS[resume.next_action.act]?.kicker} —
              </span>{" "}
              <span className="font-semibold text-on-surface">{resume.current_lesson.lesson.name}</span>
            </p>
          </div>
          <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors flex-shrink-0" />
        </button>
      )}

      <div>
        <h1 className="text-2xl font-bold text-on-surface">Learn</h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Pick a technology and work through structured lessons — basics to advanced.
        </p>
      </div>

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Boxes className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No learning content is available yet.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((t) => (
            <Link
              key={t.id}
              href={`/learn/${t.slug}`}
              className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-on-surface">{t.name}</h3>
                <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
              </div>
              <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">{t.description || "Explore lessons"}</p>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
