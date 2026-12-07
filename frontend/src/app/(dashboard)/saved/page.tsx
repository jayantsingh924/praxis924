/*
 * Praxis924 — learner: saved (bookmarked) lessons.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Bookmark, ChevronRight, Loader2 } from "lucide-react"
import { engagementService } from "@/domains/community/api/engagement-service"
import type { ContentSummary } from "@/domains/curriculum/types"

const LEVEL_STYLES: Record<string, string> = {
  basic: "text-emerald-300 bg-emerald-500/10",
  intermediate: "text-amber-300 bg-amber-500/10",
  advanced: "text-rose-300 bg-rose-500/10",
}

export default function SavedLessonsPage() {
  const router = useRouter()
  const [lessons, setLessons] = useState<ContentSummary[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    engagementService.listSavedLessons().then(setLessons).finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">Saved Lessons</h1>
        <p className="text-on-surface-variant text-sm mt-1">Lessons you've bookmarked to come back to later.</p>
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : lessons.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <Bookmark className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No saved lessons yet — bookmark a lesson from its viewer to see it here.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {lessons.map((l) => (
            <button
              key={l.id}
              onClick={() => router.push(`/learn/lessons/${l.id}`)}
              className="text-left bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5 hover:border-primary/40 hover:bg-[#1d2a23] transition-all group"
            >
              <div className="flex items-center justify-between">
                <span className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded ${LEVEL_STYLES[l.level] || ""}`}>{l.level}</span>
                <ChevronRight className="w-4 h-4 text-on-surface-variant group-hover:text-primary transition-colors" />
              </div>
              <h3 className="font-bold text-on-surface mt-2">{l.title}</h3>
              {l.summary && <p className="text-xs text-on-surface-variant mt-1 line-clamp-2">{l.summary}</p>}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
