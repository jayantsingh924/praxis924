"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuthStore } from "../../../store/use-auth-store"
import { roadmapService, RoadmapWeek as Week } from "../../../services/roadmap-service"
import { learnerService, ResumeState } from "../../../services/learner-service"
import { JOURNEY_ACTS } from "../../../lib/lucy-voice"
import { mark } from "../../../services/journey-service"
import { authService } from "../../../services/auth-service"
import { contentService } from "../../../services/content-service"
import { Technology } from "../../../services/admin-service"
import {
  // Loader2: the `mounted` hydration gate (PR #8). MessageSquare is gone with the
  // page-local "Ask Lucy" button — it lives in the app-wide launcher now.
  CheckCircle2, Lock, Play, ChevronDown, Circle, Loader2,
  Clock, CalendarClock, ArrowRight, X, Target, Wrench, Repeat, Award, Swords, Map, RefreshCw,
} from "lucide-react"
import { GuestWall } from "../../../components/guest-wall"
import { MissionToday } from "../../../components/mission-today"

const GOALS = [
  { id: "interview_prep", title: "Interview Prep", icon: Target },
  { id: "skill_enhancement", title: "Skill Enhancement", icon: Wrench },
  { id: "job_switch", title: "Job / Tech Switch", icon: Repeat },
  { id: "certification", title: "Certification", icon: Award },
]
const TIMELINES = [2, 4, 6, 8]

// Rough per-task time estimate for the weekly ETA.
const MINS = (t: { lesson_id?: string; action?: string }) => (t.lesson_id ? 20 : t.action ? 30 : 15)
const fmtMins = (m: number) => (m >= 60 ? `~${Math.round(m / 60)}h` : `~${m}m`)

export default function RoadmapPage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const user = useAuthStore((s) => s.user)
  const setUser = useAuthStore((s) => s.setUser)

  const [openWeeks, setOpenWeeks] = useState<Record<string, boolean>>({})
  const [weeks, setWeeks] = useState<Week[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // useAuthStore reads localStorage synchronously at store-creation time, so the
  // server (no window/localStorage) renders the GuestWall branch below, while the
  // client's very first paint already knows the real token and renders the real
  // page — a hydration mismatch (React #418). `mounted` is false on BOTH the
  // server render and the client's first hydration pass, so both sides emit the
  // same spinner; the real UI arrives a moment later as an ordinary
  // post-hydration update. Same pattern and same reason as (dashboard)/layout.tsx.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  // Customize-path modal
  const [showModal, setShowModal] = useState(false)
  const [technologies, setTechnologies] = useState<Technology[]>([])
  const [mGoal, setMGoal] = useState("")
  const [mTrack, setMTrack] = useState("")
  const [mWeeks, setMWeeks] = useState(4)
  const [saving, setSaving] = useState(false)
  const [regenerating, setRegenerating] = useState(false)
  const [regenDone, setRegenDone] = useState(false)

  useEffect(() => {
    if (!token) return   // guest — GuestWall renders below, no redirect
    loadRoadmap()
  }, [token])

  const applyWeeks = (data: Week[]) => {
    setWeeks(data)
    const open: Record<string, boolean> = {}
    data.forEach((w) => (open[w.id] = w.status === "active" || w.status === "completed"))
    setOpenWeeks(open)
  }

  const loadRoadmap = async () => {
    setLoading(true)
    setError(null)
    try {
      applyWeeks(await roadmapService.get())
    } catch {
      setError("Failed to load your learning roadmap.")
    } finally {
      setLoading(false)
    }
  }

  // Rebuild the roadmap from the learner's current profile (no modal needed).
  const regenerate = async () => {
    setRegenerating(true)
    setRegenDone(false)
    setError(null)
    try {
      applyWeeks(await roadmapService.generate())
      // Confirm the action even when the rebuilt plan is identical.
      setRegenDone(true)
      setTimeout(() => setRegenDone(false), 4000)
    } catch {
      setError("Failed to regenerate your roadmap.")
    } finally {
      setRegenerating(false)
    }
  }

  const openCustomize = () => {
    setMGoal(user?.goal || "skill_enhancement")
    setMTrack(user?.learning_track || "")
    setMWeeks(user?.target_timeline_weeks || 4)
    setShowModal(true)
    if (technologies.length === 0) contentService.listTechnologies().then(setTechnologies).catch(() => {})
  }

  const confirmCustomize = async () => {
    setSaving(true)
    setError(null)
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.updateProfile({
        goal: mGoal,
        learning_track: mTrack,
        target_timeline_weeks: mWeeks,
      })
      setUser(updated, epoch)
      applyWeeks(await roadmapService.generate())
      setShowModal(false)
    } catch {
      setError("Failed to generate new path.")
    } finally {
      setSaving(false)
    }
  }

  const handleToggleTask = async (taskId: string, currentStatus: string) => {
    const next = currentStatus === "completed" ? "pending" : "completed"
    try {
      setWeeks(await roadmapService.updateTask(taskId, next))
    } catch {
      /* ignore */
    }
  }

  const toggleWeek = (id: string) => setOpenWeeks((p) => ({ ...p, [id]: !p[id] }))

  const goTask = (task: Week["tasks"][number]) => {
    if (task.lesson_id) router.push(`/learn/lessons/${task.lesson_id}`)
    else if (task.action === "mock_interview") router.push("/mock-interview")
    else if (task.status !== "completed") handleToggleTask(task.id, task.status)
  }

  // Aggregate progress
  const totalTasks = weeks.reduce((s, w) => s + w.tasks.length, 0)
  const completedTasks = weeks.reduce((s, w) => s + w.tasks.filter((t) => t.status === "completed").length, 0)
  const progressPercent = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0

  // Continue CTA: the canonical server Resume (ADR 0021) — the roadmap no longer derives its
  // own "next" from task flags (that feature-local mechanism is deleted).
  const [resume, setResume] = useState<ResumeState | null>(null)
  useEffect(() => {
    learnerService.getResume().then(setResume).catch(() => setResume(null))
  }, [])
  const nextLesson = resume?.current_lesson
    ? { lesson_id: resume.current_lesson.lesson.id, title: resume.current_lesson.lesson.name }
    : null

  // Target completion date from the chosen timeline
  const targetDate = user?.target_timeline_weeks
    ? new Date(Date.now() + user.target_timeline_weeks * 7 * 86400000).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })
    : null

  // Must precede the token branch: this is the render the server and the client's
  // first pass agree on.
  if (!mounted) {
    return <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
  }

  if (!token) {
    return (
      <GuestWall
        icon={<Map className="w-7 h-7 text-primary" />}
        feature="AI Roadmap"
        description="Get a personalized week-by-week study plan built around your goal, timeline, and target role. The AI maps your curriculum into an ordered schedule — basics first, system design when you're ready."
        bullets={[
          "Set your goal: interview prep, skill upgrade, or job switch",
          "Choose a timeline: 2, 4, 6, or 8 weeks",
          "AI generates a week-by-week lesson schedule",
          "Track completion and jump straight into any lesson",
        ]}
      />
    )
  }

  return (
    <div className="space-y-6 relative pb-20">
      {/* LJX Phase A — Mode 1 (Today) is the page's default landing: the mission sits
          ABOVE the journey (owner charter: "opening the roadmap lands on Today's
          Work; the full journey sits beneath it"). One planner, two renderers — the
          dashboard shows one quiet line; this is the expanded render. */}
      <MissionToday />

      {/* Action Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
        <h3 className="font-title-md text-[#eaf2ed] font-semibold text-lg">Curriculum Progress</h3>
        <div className="flex items-center gap-2">
          <button
            className="inline-flex items-center gap-2 border border-primary/40 text-primary px-4 py-2 rounded-lg font-body-base text-sm font-bold hover:bg-primary/10 transition-colors active:scale-95 disabled:opacity-50"
            onClick={regenerate}
            disabled={loading || regenerating || saving}
            aria-busy={regenerating}
          >
            <RefreshCw className={`w-4 h-4 ${regenerating ? "animate-spin" : ""}`} />
            {regenerating ? "Regenerating…" : "Regenerate"}
          </button>
          <button
            className="bg-primary text-[#04261b] px-4 py-2 rounded-lg font-body-base text-sm font-bold hover:opacity-90 transition-opacity active:scale-95 shadow-[0_0_20px_rgba(16,224,160,0.2)] disabled:opacity-50"
            onClick={openCustomize}
            disabled={loading || regenerating}
          >
            Customize Path
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400 text-center">{error}</div>
      )}

      {regenDone && (
        <div role="status" className="rounded-lg bg-primary/10 border border-primary/30 p-3 text-sm text-primary text-center flex items-center justify-center gap-2 animate-fade">
          <CheckCircle2 className="w-4 h-4" /> Roadmap regenerated from your latest profile.
        </div>
      )}

      {loading && weeks.length === 0 ? (
        <div className="p-12 rounded-2xl flex flex-col items-center justify-center border border-[#3a4a40]/10 bg-[#18221d]/40">
          <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin mb-4" />
          <p className="text-on-surface-variant">Building your personalized study curriculum...</p>
        </div>
      ) : (
        <>
          {/* Progress Overview */}
          <section className="animate-fade">
            <div className="p-8 rounded-2xl overflow-hidden relative border border-[#3a4a40]/10 bg-[#18221d]/40">
              <div className="absolute -right-10 -top-10 w-40 h-40 bg-primary/10 rounded-full blur-3xl" />
              <div className="relative z-10 w-full">
                <h3 className="text-on-surface-variant mb-1">Overall Journey Progress</h3>
                <p className="text-on-surface text-4xl font-bold mb-4">{progressPercent}<span className="text-primary text-2xl">%</span></p>
                <div className="w-full bg-surface-container-highest rounded-full h-3 max-w-md">
                  <div className="bg-gradient-to-r from-[#10e0a0] to-[#5eead4] h-3 rounded-full shadow-[0_0_12px_rgba(16,224,160,0.4)] transition-all duration-500" style={{ width: `${progressPercent}%` }} />
                </div>
                <div className="flex flex-wrap gap-6 mt-6 items-end">
                  <div>
                    <span className="block text-on-surface-variant text-xs mb-1">COMPLETED</span>
                    <span className="text-on-surface font-bold">{completedTasks} Tasks</span>
                  </div>
                  <div>
                    <span className="block text-on-surface-variant text-xs mb-1">REMAINING</span>
                    <span className="text-on-surface font-bold">{totalTasks - completedTasks} Tasks</span>
                  </div>
                  {targetDate && (
                    <div>
                      <span className="block text-on-surface-variant text-xs mb-1 flex items-center gap-1"><CalendarClock className="w-3 h-3" /> TARGET</span>
                      <span className="text-on-surface font-bold">{targetDate}</span>
                    </div>
                  )}
                  {nextLesson && resume && (
                    // The act names the button and picks the destination. "Continue" was
                    // a word this screen chose for itself; when the pending act is the
                    // quiz, "Continue" is the wrong promise.
                    <button
                      onClick={() => router.push(`/learn/lessons/${resume.next_action.lesson_id ?? nextLesson.lesson_id}`)}
                      {...mark(true, resume.next_action.act)}
                      className="ml-auto inline-flex items-center gap-2 bg-primary text-[#04261b] font-bold px-5 py-2.5 rounded-xl shadow-[0_4px_16px_rgba(16,224,160,0.3)] hover:opacity-90 active:scale-95 transition-all"
                    >
                      <Play className="w-4 h-4 fill-current" /> {JOURNEY_ACTS[resume.next_action.act]?.cta}
                    </button>
                  )}
                </div>
                {nextLesson && resume && (
                  <p className="text-xs text-on-surface-variant mt-2">
                    {JOURNEY_ACTS[resume.next_action.act]?.kicker}: <span className="text-on-surface">{nextLesson.title}</span>
                  </p>
                )}
              </div>
            </div>
          </section>

          {/* Accordion */}
          <div className="space-y-6">
            {weeks.map((week) => {
              const isOpen = openWeeks[week.id]
              const isLocked = week.status === "locked"
              const done = week.tasks.filter((t) => t.status === "completed").length
              const pct = week.tasks.length ? Math.round((done / week.tasks.length) * 100) : 0
              const eta = fmtMins(week.tasks.reduce((s, t) => s + MINS(t), 0))
              return (
                <div key={week.id} className="relative">
                  <button
                    className={`w-full flex items-center justify-between p-6 rounded-2xl relative z-10 transition-all border bg-[#18221d] ${
                      week.status === "active" ? "border-primary/50 bg-primary/5" : "border-[#3a4a40]/20"
                    } ${isLocked ? "opacity-50 cursor-not-allowed grayscale" : "hover:border-primary/40"}`}
                    onClick={() => !isLocked && toggleWeek(week.id)}
                  >
                    <div className="flex items-center gap-6">
                      <div className={`w-12 h-12 rounded-full flex items-center justify-center shrink-0 ${
                        week.status === "completed" ? "bg-primary/20 border border-primary/40 text-primary"
                          : week.status === "active" ? "bg-primary text-[#04261b] shadow-[0_0_20px_rgba(16,224,160,0.4)]"
                          : "bg-slate-800 text-slate-400"
                      }`}>
                        {week.status === "completed" ? <CheckCircle2 className="w-6 h-6" />
                          : week.status === "active" ? <Play className="w-5 h-5 fill-current" />
                          : <Lock className="w-5 h-5" />}
                      </div>
                      {/* min-w-0 so the clamp works inside flex; line-clamp guards old saved
                          roadmaps whose week.title still holds a whole topic paragraph. */}
                      <div className="text-left min-w-0 flex-1">
                        <span
                          className="block text-xs font-bold text-primary tracking-wider uppercase line-clamp-2"
                          title={week.title}
                        >
                          {week.title}
                        </span>
                        <h4 className="text-title-md font-bold text-white">{week.subtitle}</h4>
                        <div className="flex items-center gap-3 mt-0.5 text-xs text-on-surface-variant">
                          <span className="inline-flex items-center gap-1"><Clock className="w-3 h-3" /> {eta}</span>
                        </div>
                      </div>
                    </div>
                    {!isLocked && (
                      <div className="flex items-center gap-4">
                        <div className="hidden sm:flex flex-col items-end gap-1">
                          <span className="text-body-sm text-on-surface-variant">{done} / {week.tasks.length} done</span>
                          <div className="w-24 h-1.5 bg-surface-container-highest rounded-full overflow-hidden">
                            <div className="h-full bg-primary rounded-full transition-all duration-500" style={{ width: `${pct}%` }} />
                          </div>
                        </div>
                        <ChevronDown className={`w-5 h-5 transition-transform duration-300 ${isOpen ? "rotate-180" : ""}`} />
                      </div>
                    )}
                  </button>

                  {isOpen && !isLocked && (
                    <div className="pl-4 sm:pl-16 pr-2 sm:pr-6 pt-4 space-y-4 animate-fade">
                      {week.tasks.map((task) => {
                        const isCheckpoint = task.type === "Checkpoint"
                        return (
                          <div key={task.id}
                            className={`p-4 rounded-xl flex items-center justify-between border bg-[#18221d] border-[#3a4a40]/20 lift hover:border-primary/25 ${
                              isCheckpoint ? "border-l-4 border-l-amber-400/60" : "border-l-4 border-l-primary"
                            } ${task.status === "pending" ? "opacity-90" : ""}`}>
                            <div className="flex items-center gap-4 min-w-0">
                              <button type="button" className="focus:outline-none shrink-0" onClick={() => handleToggleTask(task.id, task.status)}>
                                {task.status === "completed" ? <CheckCircle2 className="w-5 h-5 text-primary" />
                                  : <Circle className="w-5 h-5 text-slate-500 hover:text-primary transition-colors" />}
                              </button>
                              <div className="text-left min-w-0">
                                <h5 className="text-on-surface font-medium truncate">{task.title}</h5>
                                <div className="flex gap-2 mt-1">
                                  <span className={`px-2 py-0.5 rounded text-[10px] border ${isCheckpoint ? "bg-amber-500/10 border-amber-500/30 text-amber-300" : "bg-slate-800 border-outline-variant/30 text-on-surface-variant"}`}>
                                    {isCheckpoint && <Swords className="w-3 h-3 inline mr-1" />}{task.type}
                                  </span>
                                  {task.tag && task.tag !== "checkpoint" && (
                                    <span className="px-2 py-0.5 rounded text-[10px] bg-primary/10 text-primary border border-primary/20">{task.tag}</span>
                                  )}
                                </div>
                              </div>
                            </div>
                            {/* Guided default, escape available (owner ruling): the task the
                                Journey Authority actually recommends is the loud one; every
                                other task stays clickable and simply reads as ordinary. The
                                roadmap gates NOTHING — it is a recommendation surface, never
                                navigation police (A4). */}
                            <button
                              className={`shrink-0 px-4 py-2 rounded-lg text-sm transition-all active:scale-95 ${
                                task.lesson_id && task.lesson_id === resume?.next_action.lesson_id
                                  ? "bg-primary text-[#04261b] font-bold shadow-[0_4px_12px_rgba(16,224,160,0.3)]"
                                  : task.status === "completed"
                                    ? "border border-primary/40 text-primary hover:bg-primary/10"
                                    : "border border-[#3a4a40]/40 text-on-surface-variant hover:bg-[#233029]"
                              }`}
                              onClick={() => goTask(task)}
                            >
                              {task.lesson_id && task.lesson_id === resume?.next_action.lesson_id
                                ? JOURNEY_ACTS[resume.next_action.act]?.cta
                                : task.lesson_id ? (task.status === "completed" ? "Review" : "Study Now")
                                : task.action === "mock_interview" ? (task.status === "completed" ? "Done" : "Start")
                                : task.status === "completed" ? "Done" : "Mark Done"}
                            </button>
                          </div>
                        )
                      })}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}

      {/* Customize-path modal */}
      {showModal && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade" onClick={() => !saving && setShowModal(false)}>
          {/* max-h + internal scroll: with many track chips (or a short/keyboard-
              shrunk phone viewport) the stack outgrows the screen — without this
              the fixed wrapper clips it and the Generate button is unreachable. */}
          <div className="w-full max-w-lg max-h-[90vh] overflow-y-auto bg-[#151b15] border border-[#3a4a40]/40 rounded-2xl shadow-2xl p-6 space-y-5 animate-rise" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-on-surface">Customize your path</h3>
              <button onClick={() => !saving && setShowModal(false)} className="text-on-surface-variant hover:text-on-surface"><X className="w-5 h-5" /></button>
            </div>

            <div>
              <label className="block text-xs uppercase tracking-wider text-on-surface-variant mb-2">Goal</label>
              <div className="grid grid-cols-2 gap-2">
                {GOALS.map((g) => {
                  const Icon = g.icon
                  return (
                    <button key={g.id} onClick={() => setMGoal(g.id)}
                      className={`flex items-center gap-2 p-3 rounded-lg border text-sm text-left transition-all ${mGoal === g.id ? "border-primary bg-primary/10 text-primary" : "border-outline-variant text-on-surface-variant hover:border-primary/40"}`}>
                      <Icon className="w-4 h-4 shrink-0" /> {g.title}
                    </button>
                  )
                })}
              </div>
            </div>

            <div>
              <label className="block text-xs uppercase tracking-wider text-on-surface-variant mb-2">Track</label>
              <div className="flex flex-wrap gap-2">
                {technologies.map((t) => (
                  <button key={t.id} onClick={() => setMTrack(t.slug)}
                    className={`px-3 py-1.5 rounded-full border text-sm transition-all ${mTrack === t.slug ? "bg-primary/15 border-primary text-primary" : "border-outline-variant text-on-surface-variant hover:border-primary/40"}`}>
                    {t.name}
                  </button>
                ))}
                {technologies.length === 0 && <span className="text-sm text-on-surface-variant">Loading tracks…</span>}
              </div>
            </div>

            <div>
              <label className="block text-xs uppercase tracking-wider text-on-surface-variant mb-2">Timeline</label>
              <div className="grid grid-cols-4 gap-2">
                {TIMELINES.map((w) => (
                  <button key={w} onClick={() => setMWeeks(w)}
                    className={`p-3 rounded-lg border text-center transition-all ${mWeeks === w ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/40"}`}>
                    <div className={`text-lg font-bold ${mWeeks === w ? "text-primary" : "text-on-surface"}`}>{w}</div>
                    <div className="text-[10px] text-on-surface-variant">weeks</div>
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-[#3a4a40]/20">
              <p className="text-xs text-on-surface-variant max-w-[60%]">Rebuilds your plan. Lesson progress is preserved.</p>
              <button onClick={confirmCustomize} disabled={saving || !mGoal || !mTrack}
                className="inline-flex items-center gap-2 bg-primary text-[#04261b] font-bold px-5 py-2.5 rounded-lg disabled:opacity-40 active:scale-95 transition-all">
                {saving ? "Generating…" : <>Generate <ArrowRight className="w-4 h-4" /></>}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* The floating "Ask Lucy" button used to live here — it is now mounted
          app-wide in the dashboard layout (components/lucy-launcher.tsx), so
          keeping a copy here would render two overlapping buttons. */}
    </div>
  )
}
