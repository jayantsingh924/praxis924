/*
 * Praxis924 — admin: single-user detail (profile + learning progress).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { useParams, useRouter } from "next/navigation"
import Link from "next/link"
import {
  ArrowLeft, ShieldCheck, User as UserIcon, BookOpenCheck, Target, Flame,
  CalendarDays, Trophy, Loader2, CircleCheck, LogIn, LogOut, Clock, Circle,
  Hourglass, History, Download, Mail, ChevronRight, AlertTriangle,
} from "lucide-react"
import {
  adminUsersService, AttemptRecord, ManagedUser, UserProgress, UserActivity, LearnerReport,
} from "@/domains/identity/api/admin-users-service"
import { extractError } from "@/shared/api/errors"
import { downloadUserActivityReport } from "@/domains/identity/lib/user-activity-report"
// formatDuration moved to shared/lib/date.ts — it was copy-pasted here and in the PDF
// report builder, and both now share one definition.
import { formatDuration, parseUtc } from "@/shared/lib/date"
import { AttemptCard } from "@/domains/identity/components/admin/attempt-card"

/** How many recent attempts the learner page previews before you drill into a lesson. */
const ATTEMPT_PREVIEW = 15

const ENGAGEMENT_STYLE: Record<LearnerReport["engagement"]["grade"], { border: string; bg: string; text: string }> = {
  NEW: { border: "border-primary/30", bg: "bg-primary/5", text: "text-primary" },
  S: { border: "border-primary/30", bg: "bg-primary/5", text: "text-primary" },
  A: { border: "border-emerald-500/30", bg: "bg-emerald-500/5", text: "text-emerald-400" },
  B: { border: "border-primary/30", bg: "bg-primary/5", text: "text-primary" },
  C: { border: "border-amber-500/30", bg: "bg-amber-500/5", text: "text-amber-400" },
  D: { border: "border-rose-500/30", bg: "bg-rose-500/5", text: "text-rose-400" },
}

const TIMELINE_ICON: Record<UserActivity["timeline"][number]["type"], React.ReactNode> = {
  login: <LogIn className="w-4 h-4 text-emerald-400" />,
  logout: <LogOut className="w-4 h-4 text-on-surface-variant" />,
  lesson_completed: <CircleCheck className="w-4 h-4 text-primary" />,
  exercise_attempt: <Target className="w-4 h-4 text-amber-400" />,
}

export default function AdminUserDetailPage() {
  const params = useParams<{ userId: string }>()
  const router = useRouter()
  const userId = params?.userId

  const [user, setUser] = useState<ManagedUser | null>(null)
  const [progress, setProgress] = useState<UserProgress | null>(null)
  const [activity, setActivity] = useState<UserActivity | null>(null)
  const [report, setReport] = useState<LearnerReport | null>(null)
  const [attempts, setAttempts] = useState<AttemptRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [sendingEmail, setSendingEmail] = useState(false)
  const [emailStatus, setEmailStatus] = useState<string | null>(null)
  const [downloadingPdf, setDownloadingPdf] = useState(false)

  useEffect(() => {
    if (!userId) return
    let active = true
    const load = async () => {
      setLoading(true)
      try {
        const [u, p, a, at, r] = await Promise.all([
          adminUsersService.get(userId),
          adminUsersService.progress(userId),
          adminUsersService.activity(userId),
          adminUsersService.attempts(userId, { limit: ATTEMPT_PREVIEW }),
          adminUsersService.report(userId),
        ])
        if (!active) return
        setUser(u)
        setProgress(p)
        setActivity(a)
        setAttempts(at.attempts)
        setReport(r)
        setError(null)
      } catch (err) {
        if (active) setError(extractError(err, "Failed to load user"))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [userId])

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
        <Link href="/admin/users" className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface">
          <ArrowLeft className="w-4 h-4" /> Back to users
        </Link>
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">
          {error || "User not found"}
        </div>
      </div>
    )
  }

  const s = progress?.summary

  const handleDownloadReport = async () => {
    if (!report) return
    setDownloadingPdf(true)
    try {
      // Fetches and embeds the learner's real avatar image, so this is async
      // now (it used to be a synchronous jsPDF call over already-loaded data).
      await downloadUserActivityReport(report)
    } finally {
      setDownloadingPdf(false)
    }
  }

  const handleSendReengagementEmail = async () => {
    if (!userId) return
    setSendingEmail(true)
    setEmailStatus(null)
    try {
      const res = await adminUsersService.sendReengagementEmail(userId)
      setEmailStatus(res.message)
    } catch (err) {
      setEmailStatus(extractError(err, "Failed to send email"))
    } finally {
      setSendingEmail(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* flex-wrap + short mobile labels: the two long buttons exceed a 375px
          row and made the whole page scroll sideways on phones. */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/admin/users" className="inline-flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to users
        </Link>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleSendReengagementEmail}
            disabled={sendingEmail}
            className="inline-flex items-center gap-2 bg-[#18221d] border border-[#3a4a40]/30 text-on-surface px-4 py-2 rounded-lg text-sm font-bold hover:bg-[#20302a] active:scale-95 transition-all disabled:opacity-60"
          >
            {sendingEmail ? <Loader2 className="w-4 h-4 animate-spin" /> : <Mail className="w-4 h-4" />}
            <span className="hidden sm:inline">Send "come back" email</span>
            <span className="sm:hidden">Email</span>
          </button>
          <button
            type="button"
            onClick={handleDownloadReport}
            disabled={!report || downloadingPdf}
            className="inline-flex items-center gap-2 bg-primary text-[#04261b] px-4 py-2 rounded-lg text-sm font-bold hover:opacity-90 active:scale-95 transition-all disabled:opacity-60"
          >
            {downloadingPdf ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            <span className="hidden sm:inline">Download report (PDF)</span>
            <span className="sm:hidden">PDF</span>
          </button>
        </div>
      </div>
      {emailStatus && (
        <div className="rounded-lg bg-primary/10 border border-primary/20 px-4 py-2.5 text-sm text-primary">
          {emailStatus}
        </div>
      )}

      {/* Profile header */}
      <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-6 flex flex-col sm:flex-row sm:items-center gap-4">
        <div className="w-14 h-14 rounded-full bg-primary/10 flex items-center justify-center shrink-0 overflow-hidden">
          {user.avatar_url ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={user.avatar_url} alt="" className="w-full h-full object-cover" />
          ) : user.role === "admin" ? (
            <ShieldCheck className="w-7 h-7 text-primary" />
          ) : (
            <UserIcon className="w-7 h-7 text-primary" />
          )}
        </div>
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-bold text-on-surface">{user.full_name}</h1>
          <p className="text-sm text-on-surface-variant truncate">{user.email}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <span className={`text-[11px] px-2 py-0.5 rounded ${user.role === "admin" ? "text-primary bg-primary/10" : "text-on-surface-variant bg-[#0f1714]"}`}>
              {user.role === "admin" ? "Admin" : "Learner"}
            </span>
            {user.is_active ? (
              <span className="text-[11px] text-emerald-300 bg-emerald-500/10 px-2 py-0.5 rounded">Active</span>
            ) : (
              <span className="text-[11px] text-amber-300 bg-amber-500/10 px-2 py-0.5 rounded">Inactive</span>
            )}
            {/* Presence — a distinct concept from the account-status pill above:
                "Active" there means the account isn't deactivated; this means
                the learner is on the platform RIGHT NOW. */}
            {report?.presence.is_online && (
              <span className="inline-flex items-center gap-1 text-[11px] text-emerald-300 bg-emerald-500/10 px-2 py-0.5 rounded">
                <Circle className="w-2 h-2 fill-emerald-400 text-emerald-400" /> Online now
              </span>
            )}
            {user.target_role && (
              <span className="text-[11px] text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
                🎯 {user.target_role}
              </span>
            )}
          </div>
        </div>
        <div className="text-xs text-on-surface-variant sm:text-right shrink-0 space-y-1">
          <div>Joined {parseUtc(user.created_at).toLocaleDateString()}</div>
          {/* Renamed from "Last active" — that label previously implied ANY
              activity while only counting lesson/exercise history, which is
              exactly how a login-only learner read as "Last active: never"
              here while the PDF separately showed a recent login. */}
          <div>
            Last learning activity:{" "}
            {progress?.last_active
              ? parseUtc(progress.last_active).toLocaleString()
              : "none recorded"}
          </div>
        </div>
      </div>

      {/* Currently Learning (admin-active-learners-drilldown) — the SAME shared
          signal (analytics_metrics_service.current_lesson_for_users) the
          active-learners list uses, so this page and that list can never
          disagree about "what are they working on". Explicit absence, never a
          blank gap. */}
      {report && (
        <div className="rounded-xl border border-[#3a4a40]/20 bg-[#18221d]/40 p-5">
          <p className="text-[11px] uppercase tracking-wider text-on-surface-variant mb-1.5">Currently learning</p>
          {report.current_lesson ? (
            <div className="flex items-center gap-2">
              <BookOpenCheck className="w-4 h-4 text-primary shrink-0" />
              <p className="text-sm text-on-surface">
                <span className="font-semibold">{report.current_lesson.technology}</span>
                {" › "}
                {report.current_lesson.domain}
                {" › "}
                {report.current_lesson.framework}
                {" — "}
                {report.current_lesson.title}
              </p>
            </div>
          ) : (
            <p className="text-sm text-on-surface-variant">Not currently on a lesson.</p>
          )}
        </div>
      )}

      {/* Learning status / Engagement — ADAPTIVE, matching the PDF: a learner
          who has never completed a lesson or attempted an exercise gets a
          factual "Not Started" card, never the scored engagement grade (which
          can mathematically read as "At Risk" for a brand-new, simply-hasn't-
          begun learner). Shown on-screen for the first time — previously this
          only existed inside the downloaded PDF, and only in its scored form. */}
      {report && report.learning_progress.status === "not_started" ? (
        <div className="rounded-xl border p-5 border-primary/30 bg-primary/5">
          <p className="text-[11px] uppercase tracking-wider text-on-surface-variant mb-1">Learning status</p>
          <p className="text-lg font-bold text-primary">Not Started</p>
          <p className="text-sm text-on-surface-variant mt-1">
            Joined {parseUtc(user.created_at).toLocaleDateString()}. No lessons or exercises attempted yet.
          </p>
        </div>
      ) : report && (
        <div className={`rounded-xl border p-5 ${ENGAGEMENT_STYLE[report.engagement.grade].border} ${ENGAGEMENT_STYLE[report.engagement.grade].bg}`}>
          <p className="text-[11px] uppercase tracking-wider text-on-surface-variant mb-1">Engagement</p>
          <p className={`text-lg font-bold ${ENGAGEMENT_STYLE[report.engagement.grade].text}`}>
            {report.engagement.headline}
            {report.engagement.score !== null && <span className="font-normal text-on-surface-variant"> · {report.engagement.score}/100</span>}
          </p>
          <p className="text-sm text-on-surface-variant mt-1">{report.engagement.verdict}</p>
        </div>
      )}

      {/* Recommended action — its own block, shown whenever the canonical
          report names one (either "hasn't started yet" or "has gone quiet"),
          not folded into the status card above. */}
      {report && report.recommendation.action !== "none" && report.recommendation.reason && (
        <div className={`flex items-start gap-2 rounded-lg p-3 border ${report.recommendation.action === "re_engage" ? "border-rose-500/30 bg-rose-500/5" : "border-primary/30 bg-primary/5"}`}>
          <AlertTriangle className={`w-4 h-4 shrink-0 mt-0.5 ${report.recommendation.action === "re_engage" ? "text-rose-400" : "text-primary"}`} />
          <div>
            <p className={`text-xs font-bold uppercase tracking-wider ${report.recommendation.action === "re_engage" ? "text-rose-400" : "text-primary"}`}>
              {report.recommendation.action === "re_engage" ? "Recommended action — re-engage" : "Recommended next step"}
            </p>
            <p className="text-sm text-on-surface-variant mt-0.5">{report.recommendation.reason}</p>
          </div>
        </div>
      )}

      {/* Progress summary */}
      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3">Learning progress</h2>
        {s ? (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <ProgressTile
              icon={<BookOpenCheck className="w-4 h-4" />}
              label="Lessons completed"
              value={`${s.lessons_completed} / ${s.lessons_total}`}
              sub={
                report
                  ? `${s.completion_pct}% completed · ${report.learning_progress.lessons_remaining} remaining`
                  : `${s.completion_pct}% of published`
              }
            />
            <ProgressTile
              icon={<Target className="w-4 h-4" />}
              label="Exercise accuracy"
              // "—" rather than "0%" with zero attempts — 0% reads as "got
              // everything wrong", not "hasn't tried yet".
              value={s.exercises_attempted > 0 ? `${s.accuracy_pct}%` : "—"}
              sub={`${s.exercises_correct} / ${s.exercises_attempted} correct`}
            />
            <ProgressTile
              icon={<Flame className="w-4 h-4" />}
              label="Current streak"
              value={`${s.streak_days} day${s.streak_days === 1 ? "" : "s"}`}
              sub="consecutive activity"
            />
            <ProgressTile
              icon={<CalendarDays className="w-4 h-4" />}
              label="Active days"
              value={String(s.active_days)}
              sub="total days with activity"
            />
          </div>
        ) : (
          <p className="text-sm text-on-surface-variant">No progress data.</p>
        )}
      </div>

      {/* Platform usage (renamed from "Engagement" — that label now belongs to
          the risk/grade card above; this section is raw session/time data,
          a different concept entirely, and the two must not share a heading).
          Time fields render "Not tracked" instead of "0s" when there is no
          login at all — a bare 0s here previously read as broken, not absent. */}
      {report && (
        <div>
          <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3">Platform usage</h2>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <ProgressTile
              icon={<LogIn className="w-4 h-4" />}
              label="Sessions"
              value={String(report.sessions.login_count)}
              sub={
                report.sessions.last_login_at
                  ? `last ${parseUtc(report.sessions.last_login_at).toLocaleDateString()}`
                  : "never logged in"
              }
            />
            <ProgressTile
              icon={<Clock className="w-4 h-4" />}
              label="Time on platform"
              // Covers both cases that used to render as a bare, broken-looking
              // "0s": genuinely untracked (null, no login ever) and a real but
              // negligible measured value — a human reads both the same way.
              value={report.sessions.total_time_seconds ? formatDuration(report.sessions.total_time_seconds) : "Not enough activity"}
              sub="active time, idle excluded"
            />
            <ProgressTile
              icon={<Hourglass className="w-4 h-4" />}
              label="Avg session"
              value={report.sessions.avg_session_seconds ? formatDuration(report.sessions.avg_session_seconds) : "Not available"}
              sub={`across ${report.sessions.login_count} session${report.sessions.login_count === 1 ? "" : "s"}`}
            />
            <ProgressTile
              icon={<BookOpenCheck className="w-4 h-4" />}
              label="Time on lessons"
              value={activity ? formatDuration(activity.totals.total_lesson_seconds) : "—"}
              sub="reading + practice"
            />
          </div>
        </div>
      )}

      {/* Recent completions */}
      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3">Recent lesson completions</h2>
        {progress && progress.recent_completions.length > 0 ? (
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
            {progress.recent_completions.map((c) => (
              // Clickable: the point of the drill-down. Rows carried `lesson_id` all
              // along and simply never linked anywhere.
              <Link
                key={c.lesson_id}
                href={`/admin/users/${userId}/lessons/${c.lesson_id}`}
                className="flex items-center gap-3 px-4 py-3 bg-[#18221d]/60 hover:bg-[#20302a]/60 transition-colors"
              >
                <CircleCheck className="w-4 h-4 text-emerald-400 shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm text-on-surface truncate">{c.title}</div>
                  <div className="text-xs text-on-surface-variant">
                    {c.completed_at ? parseUtc(c.completed_at).toLocaleString() : ""}
                  </div>
                </div>
                {c.challenge_passed && (
                  <span className="inline-flex items-center gap-1 text-[11px] text-primary bg-primary/10 px-2 py-0.5 rounded shrink-0">
                    <Trophy className="w-3 h-3" /> Challenge passed
                  </span>
                )}
                <ChevronRight className="w-4 h-4 text-on-surface-variant/40 shrink-0" />
              </Link>
            ))}
          </div>
        ) : (
          <div className="text-center py-10 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
            No lessons completed yet.
          </div>
        )}
      </div>

      {/* Login history */}
      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3">Login history</h2>
        {activity && activity.sessions.length > 0 ? (
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10">
            {activity.sessions.map((s) => (
              <div key={s.id} className="flex items-center gap-3 px-4 py-3 bg-[#18221d]/60">
                {s.is_online ? (
                  <Circle className="w-3 h-3 text-emerald-400 fill-emerald-400 shrink-0" />
                ) : (
                  <LogIn className="w-4 h-4 text-on-surface-variant shrink-0" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="text-sm text-on-surface">
                    {parseUtc(s.login_at).toLocaleString()}
                    {s.is_online && <span className="ml-2 text-[11px] text-emerald-400">Online now</span>}
                  </div>
                  <div className="text-xs text-on-surface-variant truncate">
                    {s.ip_address || "IP unknown"}
                    {s.user_agent ? ` · ${s.user_agent}` : ""}
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="text-sm text-on-surface flex items-center gap-1 justify-end">
                    <Clock className="w-3.5 h-3.5 text-on-surface-variant" /> {formatDuration(s.duration_seconds)}
                  </div>
                  <div className="text-[11px] text-on-surface-variant">
                    {s.ended_at ? "logged out" : s.is_online ? "in progress" : "last seen " + parseUtc(s.last_seen_at).toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-10 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
            No login history yet.
          </div>
        )}
      </div>

      {/* Time spent per lesson */}
      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3">Time spent per lesson</h2>
        {activity && activity.lesson_time.length > 0 ? (
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
            {activity.lesson_time.map((lt) => (
              <Link
                key={lt.lesson_id}
                href={`/admin/users/${userId}/lessons/${lt.lesson_id}`}
                className="flex items-center gap-3 px-4 py-3 bg-[#18221d]/60 hover:bg-[#20302a]/60 transition-colors"
              >
                <Hourglass className="w-4 h-4 text-primary shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm text-on-surface truncate">{lt.title}</div>
                  <div className="text-xs text-on-surface-variant">
                    Last viewed {parseUtc(lt.last_heartbeat_at).toLocaleString()}
                  </div>
                </div>
                <div className="text-sm text-on-surface font-medium shrink-0">{formatDuration(lt.total_seconds)}</div>
                <ChevronRight className="w-4 h-4 text-on-surface-variant/40 shrink-0" />
              </Link>
            ))}
          </div>
        ) : (
          <div className="text-center py-10 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
            No lesson time tracked yet.
          </div>
        )}
      </div>

      {/* Exercise attempts.
          The timeline below can only ever say "answered an exercise correctly" — the
          events it merges carry no exercise reference. This section is the actual
          answer history: expand a row for the question the learner saw, what they
          picked, and what was right. */}
      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3 flex items-center gap-2">
          <Target className="w-4 h-4" /> Recent exercise attempts
        </h2>
        {attempts.length > 0 ? (
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden">
            {attempts.map((a) => (
              <AttemptCard key={a.attempt_id} attempt={a} showLesson />
            ))}
          </div>
        ) : (
          <div className="text-center py-10 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
            No exercise attempts recorded yet.
          </div>
        )}
      </div>

      {/* Unified activity timeline */}
      <div>
        <h2 className="text-sm uppercase tracking-wider text-on-surface-variant mb-3 flex items-center gap-2">
          <History className="w-4 h-4" /> Activity timeline
        </h2>
        {activity && activity.timeline.length > 0 ? (
          <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 max-h-[32rem] overflow-y-auto">
            {activity.timeline.map((e, i) => (
              <div key={`${e.type}-${e.at}-${i}`} className="flex items-center gap-3 px-4 py-2.5 bg-[#18221d]/60">
                {TIMELINE_ICON[e.type]}
                <div className="flex-1 min-w-0 text-sm text-on-surface truncate">{e.label}</div>
                <div className="text-xs text-on-surface-variant shrink-0">{parseUtc(e.at).toLocaleString()}</div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-10 text-on-surface-variant text-sm border border-dashed border-[#3a4a40]/30 rounded-xl">
            No activity recorded yet.
          </div>
        )}
      </div>
    </div>
  )
}

function ProgressTile({
  icon, label, value, sub,
}: { icon: React.ReactNode; label: string; value: string; sub: string }) {
  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-4">
      <div className="flex items-center gap-2 text-on-surface-variant text-xs">
        <span className="text-primary">{icon}</span> {label}
      </div>
      <div className="text-xl font-bold text-on-surface mt-1.5">{value}</div>
      <div className="text-[11px] text-on-surface-variant mt-0.5">{sub}</div>
    </div>
  )
}
