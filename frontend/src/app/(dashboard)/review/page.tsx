/*
 * Praxis924 — spaced-repetition review queue page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Brain, CheckCircle2, XCircle, Loader2, CalendarClock, ChevronRight } from "lucide-react"
import { progressService, ReviewItem } from "../../../services/progress-service"

const INTERVAL_LABELS = ["Tomorrow", "3 days", "1 week", "2 weeks", "1 month"]

function daysDiff(dateStr: string): number {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const target = new Date(dateStr)
  target.setHours(0, 0, 0, 0)
  return Math.round((today.getTime() - target.getTime()) / 86_400_000)
}

export default function ReviewPage() {
  const router = useRouter()
  const [queue, setQueue] = useState<ReviewItem[]>([])
  const [loading, setLoading] = useState(true)
  const [reviewing, setReviewing] = useState<string | null>(null)
  const [done, setDone] = useState<Set<string>>(new Set())
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    progressService
      .getReviewQueue()
      .then(setQueue)
      // Without a catch, a failed fetch rendered the success state
      // ("All caught up!") instead of telling the user something broke.
      .catch(() => setError("Couldn't load your review queue. Please refresh to try again."))
      .finally(() => setLoading(false))
  }, [])

  const handle = async (lessonId: string, remembered: boolean) => {
    setReviewing(lessonId)
    setError(null)
    try {
      await progressService.markReviewed(lessonId, remembered)
      setDone((prev) => new Set(prev).add(lessonId))
    } catch {
      setError("Couldn't save your review — check your connection and try again.")
    } finally {
      setReviewing(null)
    }
  }

  const pending = queue.filter((r) => !done.has(r.lesson_id))

  return (
    <div className="space-y-6 max-w-2xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
          <Brain className="w-6 h-6 text-primary" /> Review Queue
        </h1>
        <p className="text-on-surface-variant text-sm mt-1">
          Revisit lessons using spaced repetition — the more you remember, the less often they appear.
        </p>
      </div>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="w-6 h-6 animate-spin text-primary" />
        </div>
      ) : error && queue.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant text-sm">
          Review queue unavailable.
        </div>
      ) : queue.length === 0 ? (
        <div className="text-center py-16 text-on-surface-variant">
          <CalendarClock className="w-12 h-12 mx-auto mb-4 opacity-30" />
          <p className="font-bold text-on-surface mb-1">All caught up!</p>
          <p className="text-sm">No lessons due for review right now. Keep learning to grow the queue.</p>
        </div>
      ) : (
        <>
          <p className="text-xs text-on-surface-variant">
            {pending.length} of {queue.length} remaining
          </p>
          <div className="space-y-3">
            {queue.map((item) => {
              const isDone = done.has(item.lesson_id)
              const overdueDays = daysDiff(item.next_review_date)
              return (
                <div
                  key={item.lesson_id}
                  className={`rounded-xl border p-4 transition-all ${
                    isDone
                      ? "border-[#3a4a40]/10 bg-[#18221d]/40 opacity-50"
                      : "border-[#3a4a40]/20 bg-[#18221d]"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <button
                        onClick={() => router.push(`/learn/lessons/${item.lesson_id}`)}
                        className="font-bold text-on-surface hover:text-primary transition-colors text-left flex items-center gap-1 group"
                      >
                        {item.lesson_title}
                        <ChevronRight className="w-4 h-4 opacity-0 group-hover:opacity-100 transition-opacity" />
                      </button>
                      <div className="flex items-center gap-3 mt-1">
                        <span className="text-xs text-on-surface-variant">
                          {overdueDays > 0
                            ? `${overdueDays} day${overdueDays !== 1 ? "s" : ""} overdue`
                            : "Due today"}
                        </span>
                        {item.interval_index < INTERVAL_LABELS.length && (
                          <span className="text-xs text-on-surface-variant">
                            · Next: {INTERVAL_LABELS[Math.min(item.interval_index + 1, INTERVAL_LABELS.length - 1)]}
                          </span>
                        )}
                      </div>
                    </div>

                    {!isDone && (
                      <div className="flex gap-2 shrink-0">
                        <button
                          disabled={reviewing === item.lesson_id}
                          onClick={() => handle(item.lesson_id, false)}
                          title="Forgot"
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold border border-red-500/20 text-red-400 hover:bg-red-500/10 transition-colors disabled:opacity-50"
                        >
                          <XCircle className="w-4 h-4" /> Forgot
                        </button>
                        <button
                          disabled={reviewing === item.lesson_id}
                          onClick={() => handle(item.lesson_id, true)}
                          title="Remembered"
                          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-primary/10 text-primary hover:bg-primary/20 transition-colors disabled:opacity-50"
                        >
                          {reviewing === item.lesson_id
                            ? <Loader2 className="w-4 h-4 animate-spin" />
                            : <CheckCircle2 className="w-4 h-4" />}
                          Remembered
                        </button>
                      </div>
                    )}
                    {isDone && <CheckCircle2 className="w-5 h-5 text-primary shrink-0 mt-0.5" />}
                  </div>
                </div>
              )
            })}
          </div>

          {done.size === queue.length && queue.length > 0 && (
            <div className="text-center py-8">
              <CheckCircle2 className="w-10 h-10 mx-auto mb-3 text-primary" />
              <p className="font-bold text-on-surface">Session complete!</p>
              <p className="text-sm text-on-surface-variant mt-1">All {queue.length} lessons reviewed.</p>
            </div>
          )}
        </>
      )}
    </div>
  )
}
