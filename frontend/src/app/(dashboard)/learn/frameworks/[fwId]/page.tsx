/*
 * Praxis924 — learner: published lessons under a framework (vertical timeline).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import { ArrowLeft, BookOpen, Loader2, ChevronRight, Sparkles, Check } from "lucide-react"
import { contentService } from "../../../../../services/content-service"
import { progressService } from "../../../../../services/progress-service"
import type { ContentSummary, Framework } from "../../../../../services/admin-service"
import { extractError } from "../../../../../services/admin-service"

const LEVEL_STYLES: Record<string, string> = {
  basic: "text-emerald-300 bg-emerald-500/10",
  intermediate: "text-amber-300 bg-amber-500/10",
  advanced: "text-rose-300 bg-rose-500/10",
}
const LEVEL_ORDER: Record<string, number> = { basic: 0, intermediate: 1, advanced: 2 }

export default function LearnLessonsPage() {
  const router = useRouter()
  const params = useParams()
  const fwId = params.fwId as string
  const [framework, setFramework] = useState<Framework | null>(null)
  const [items, setItems] = useState<ContentSummary[]>([])
  const [completed, setCompleted] = useState<Set<string>>(new Set())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    contentService
      .getFramework(fwId)
      .then(setFramework)
      .catch(() => {})

    contentService
      .listLessons(fwId)
      .then((data) =>
        setItems(
          [...data].sort(
            (a, b) => (LEVEL_ORDER[a.level] - LEVEL_ORDER[b.level]) || (a.order_index - b.order_index)
          )
        )
      )
      .catch((e) => setError(extractError(e, "Failed to load")))
      .finally(() => setLoading(false))
    progressService.completedLessonIds().then((ids) => setCompleted(new Set(ids))).catch(() => {})
  }, [fwId])

  return (
    <div className="space-y-6">
      <Link href="/learn" className="inline-flex items-center gap-1 text-sm text-on-surface-variant hover:text-on-surface">
        <ArrowLeft className="w-4 h-4" /> Library
      </Link>
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface">{framework?.name || "Lessons"}</h1>
          <p className="text-on-surface-variant text-sm mt-1">{framework?.description || "Follow the path from basics → advanced."}</p>
        </div>
        {items.length > 0 && (
          <Link
            href={`/learn/frameworks/${fwId}/interview`}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-xs font-bold bg-gradient-to-r from-purple-600 to-indigo-600 text-white shadow-lg shadow-purple-500/10 hover:from-purple-700 hover:to-indigo-700 active:scale-95 transition-all w-fit"
          >
            <Sparkles className="w-4 h-4" /> Mock Interview
          </Link>
        )}
      </div>

      {framework?.learning_outcome && (
        <div className="bg-[#18221d] border border-primary/20 rounded-2xl p-6 relative overflow-hidden shadow-md">
          <div className="absolute right-0 top-0 translate-x-4 -translate-y-4 w-24 h-24 bg-primary/5 rounded-full blur-2xl pointer-events-none" />
          <h2 className="text-xs uppercase tracking-wider font-extrabold text-primary mb-2">Learning Outcome</h2>
          <p className="text-sm text-on-surface-variant leading-relaxed">{framework.learning_outcome}</p>
        </div>
      )}

      {error && <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <BookOpen className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No published lessons here yet.
        </div>
      ) : (
        /* Vertical timeline — zigzag on sm+, single column on mobile */
        <div className="relative max-w-3xl mx-auto pt-2">
          {/* Center connector line (sm+) */}
          <div className="hidden sm:block absolute top-0 bottom-0 left-1/2 -translate-x-1/2 w-0.5 bg-[#3a4a40]/25" />
          {/* Left rail line (mobile) */}
          <div className="sm:hidden absolute top-0 bottom-0 left-[15px] w-0.5 bg-[#3a4a40]/25" />

          <div className="space-y-6 sm:space-y-10">
            {items.map((c, idx) => {
              const isEven = idx % 2 === 0
              const done = completed.has(c.id)
              return (
                <div
                  key={c.id}
                  className={`relative flex items-center ${isEven ? "sm:flex-row-reverse" : "sm:flex-row"}`}
                >
                  {/* Node dot */}
                  <div className={`absolute left-[15px] sm:left-1/2 -translate-x-1/2 z-10 w-8 h-8 rounded-full border-4 border-[#0f1714] grid place-items-center text-[11px] font-bold ${
                    done ? "bg-emerald-500 text-[#0f1714]" : "bg-[#233029] text-on-surface-variant"
                  }`}>
                    {done ? <Check className="w-4 h-4" /> : idx + 1}
                  </div>

                  {/* Card */}
                  <div className="w-full pl-12 sm:pl-0 sm:w-[45%]">
                    <button
                      onClick={() => router.push(`/learn/lessons/${c.id}`)}
                      className="w-full text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-2xl p-5 hover:border-primary/50 hover:bg-[#1d2a23] hover:shadow-lg hover:shadow-primary/5 transition-all group"
                    >
                      <div className="flex items-center justify-between gap-3 mb-2">
                        <span className={`text-[10px] uppercase tracking-wider px-2 py-0.5 rounded ${LEVEL_STYLES[c.level] || ""}`}>
                          {c.level}
                        </span>
                        {done ? (
                          <span className="inline-flex items-center gap-1 text-[10px] font-bold text-emerald-300">
                            <Check className="w-3 h-3" /> Completed
                          </span>
                        ) : (
                          <span className="text-[11px] font-bold text-on-surface-variant">Lesson {idx + 1}</span>
                        )}
                      </div>
                      <h3 className="font-bold text-on-surface group-hover:text-primary transition-colors">{c.title}</h3>
                      {(c.summary || c.topic) && (
                        <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">{c.summary || c.topic}</p>
                      )}
                      <div className="flex items-center gap-1 text-xs text-primary mt-3 opacity-0 group-hover:opacity-100 transition-opacity">
                        Start lesson <ChevronRight className="w-3.5 h-3.5" />
                      </div>
                    </button>
                  </div>

                  {/* Spacer to balance the zigzag (sm+) */}
                  <div className="hidden sm:block sm:w-[45%]" />
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
