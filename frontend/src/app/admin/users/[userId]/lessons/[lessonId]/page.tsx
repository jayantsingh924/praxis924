/*
 * Praxis924 — admin: what ONE learner did on ONE lesson.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The deepest level of the learner drill-down. The user page could say "answered an
 * exercise incorrectly"; this says which question, what they picked, what was right,
 * and how long they took — which is the difference between knowing a learner is
 * struggling and knowing what to do about it.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams } from "next/navigation"
import Link from "next/link"
import {
  ArrowLeft, BookOpen, CircleCheck, Hourglass, Loader2, Target, Trophy,
} from "lucide-react"
import {
  adminUsersService, AttemptRecord, ManagedUser, UserActivity, UserProgress,
} from "../../../../../../services/admin-users-service"
import { extractError } from "../../../../../../services/admin-service"
import { AttemptCard } from "../../../../_components/attempt-card"
import { formatDuration, parseUtc } from "../../../../../../utils/date"

export default function AdminLearnerLessonPage() {
  const params = useParams<{ userId: string; lessonId: string }>()
  const userId = params?.userId
  const lessonId = params?.lessonId

  const [user, setUser] = useState<ManagedUser | null>(null)
  const [attempts, setAttempts] = useState<AttemptRecord[]>([])
  const [progress, setProgress] = useState<UserProgress | null>(null)
  const [activity, setActivity] = useState<UserActivity | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!userId || !lessonId) return
    let active = true
    const load = async () => {
      setLoading(true)
      try {
        // Four calls because this is a deep link — a visitor may land here directly
        // rather than via the user page, so nothing can be assumed already loaded.
        const [u, at, p, ac] = await Promise.all([
          adminUsersService.get(userId),
          adminUsersService.attempts(userId, { lesson_id: lessonId, limit: 100 }),
          adminUsersService.progress(userId),
          adminUsersService.activity(userId),
        ])
        if (!active) return
        setUser(u)
        setAttempts(at.attempts)
        setProgress(p)
        setActivity(ac)
        setError(null)
      } catch (err) {
        if (active) setError(extractError(err, "Failed to load lesson activity"))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [userId, lessonId])

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24">
        <Loader2 className="w-7 h-7 text-primary animate-spin" />
      </div>
    )
  }

  if (error || !user) {
    return (
      <div className="space-y-4">
        <BackLink userId={userId} />
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">
          {error || "User not found"}
        </div>
      </div>
    )
  }

  const timeEntry = activity?.lesson_time.find((t) => t.lesson_id === lessonId)
  const completion = progress?.recent_completions.find((c) => c.lesson_id === lessonId)
  // Title can come from three places, and all three can be missing: the learner may
  // have attempted a lesson that was later deleted. Falling back to the id keeps the
  // page usable instead of rendering a blank heading.
  const title =
    timeEntry?.title ?? completion?.title ?? attempts.find((a) => a.lesson_title)?.lesson_title ?? null

  const correct = attempts.filter((a) => a.is_correct).length
  const accuracy = attempts.length ? Math.round((correct / attempts.length) * 100) : 0

  return (
    <div className="space-y-8">
      <BackLink userId={userId} />

      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-6">
        <div className="flex items-start gap-3">
          <BookOpen className="w-6 h-6 text-primary shrink-0 mt-1" />
          <div className="min-w-0">
            <h1 className="text-xl sm:text-2xl font-bold text-on-surface break-words">
              {title ?? <span className="text-on-surface-variant italic">Lesson no longer exists</span>}
            </h1>
            <p className="text-sm text-on-surface-variant">
              {user.full_name} · {user.email}
            </p>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-2">
          {completion ? (
            <Chip tone="good" icon={<CircleCheck className="w-3.5 h-3.5" />}>
              Completed {completion.completed_at ? parseUtc(completion.completed_at).toLocaleDateString() : ""}
            </Chip>
          ) : (
            <Chip tone="muted">Not completed</Chip>
          )}
          {completion?.challenge_passed && (
            <Chip tone="good" icon={<Trophy className="w-3.5 h-3.5" />}>Challenge passed</Chip>
          )}
          {timeEntry && (
            <Chip tone="muted" icon={<Hourglass className="w-3.5 h-3.5" />}>
              {formatDuration(timeEntry.total_seconds)} on this lesson
            </Chip>
          )}
          {attempts.length > 0 && (
            <Chip tone={accuracy >= 70 ? "good" : "warn"} icon={<Target className="w-3.5 h-3.5" />}>
              {correct}/{attempts.length} correct · {accuracy}%
            </Chip>
          )}
        </div>
      </div>

      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3">
          Exercise attempts {attempts.length > 0 && <span className="text-on-surface-variant/50">({attempts.length})</span>}
        </h2>
        {attempts.length > 0 ? (
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
            {attempts.map((a, i) => (
              // First one open, so the page shows real content on arrival rather than
              // a list of closed rows the admin has to go hunting through.
              <AttemptCard key={a.attempt_id} attempt={a} defaultOpen={i === 0} />
            ))}
          </div>
        ) : (
          <div className="text-center py-10 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
            This learner has not attempted any exercises on this lesson.
          </div>
        )}
      </div>
    </div>
  )
}

function BackLink({ userId }: { userId?: string }) {
  return (
    <Link
      href={userId ? `/admin/users/${userId}` : "/admin/users"}
      className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors"
    >
      <ArrowLeft className="w-4 h-4" /> Back to learner
    </Link>
  )
}

function Chip({
  children, tone, icon,
}: { children: React.ReactNode; tone: "good" | "warn" | "muted"; icon?: React.ReactNode }) {
  const cls =
    tone === "good"
      ? "text-emerald-300 bg-emerald-500/10"
      : tone === "warn"
        ? "text-amber-300 bg-amber-500/10"
        : "text-on-surface-variant bg-[#0f1714]"
  return (
    <span className={`inline-flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded ${cls}`}>
      {icon}
      {children}
    </span>
  )
}
