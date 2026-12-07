/*
 * Praxis924 — learner: "My Notes" across all lessons.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Loader2, NotebookPen } from "lucide-react"
import { engagementService, LessonNoteWithLesson } from "@/domains/community/api/engagement-service"
import { SECTION_LABELS } from "@/domains/curriculum/types"

export default function MyNotesPage() {
  const [notes, setNotes] = useState<LessonNoteWithLesson[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    engagementService.listMyNotes().then(setNotes).finally(() => setLoading(false))
  }, [])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-on-surface">My Notes</h1>
        <p className="text-on-surface-variant text-sm mt-1">Everything you've noted down while reading, across all lessons.</p>
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : notes.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <NotebookPen className="w-10 h-10 mx-auto mb-3 opacity-50" />
          No notes yet — open a lesson and start jotting things down.
        </div>
      ) : (
        <div className="space-y-3">
          {notes.map((n) => (
            <Link
              key={n.id}
              href={`/learn/lessons/${n.content_id}`}
              className="block bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4 hover:border-primary/40 transition-colors"
            >
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <span className="text-xs font-semibold text-primary truncate">{n.lesson_title}</span>
                <span className="text-[10px] text-on-surface-variant shrink-0">
                  {new Date(n.created_at).toLocaleDateString()}
                </span>
              </div>
              {n.section_label && (
                <span className="text-[10px] uppercase tracking-wider text-on-surface-variant">
                  {(SECTION_LABELS as Record<string, string>)[n.section_label] || n.section_label}
                </span>
              )}
              <p className="text-sm text-on-surface mt-1 whitespace-pre-wrap line-clamp-3">{n.content}</p>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
