"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuthStore } from "../../../store/use-auth-store"
import { roadmapService, RoadmapWeek as Week } from "../../../services/roadmap-service"
import { learnerService, LearnerState } from "../../../services/learner-service"
import { JOURNEY_ACTS } from "../../../lib/lucy-voice"
import { authService } from "../../../services/auth-service"
import { contentService } from "../../../services/content-service"
import { Technology } from "../../../services/admin-service"
import {
  // Loader2: the `mounted` hydration gate (PR #8). MessageSquare is gone with the
  // page-local "Ask Lucy" button — it lives in the app-wide launcher now.
  CheckCircle2, Lock, Play, ChevronDown, Circle, Loader2,
  Clock, CalendarClock, ArrowRight, X, Target, Wrench, Repeat, Award, Swords, Map, RefreshCw, BookOpen, Mic,
} from "lucide-react"
import { GuestWall } from "../../../components/guest-wall"
import { MissionToday } from "../../../components/mission-today"
import { YourPlan } from "../../../components/your-plan"
import { LearningCalendar } from "../../../components/learning-calendar"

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

  // Phase B: one read (/learner/state) carries Resume + path progress + the ordered
  // unlocks list — everything the position card states, all canonical (D7: this page
  // derives nothing). `resume` keeps highlighting the Authority's task row below.
  const [lstate, setLstate] = useState<LearnerState | null>(null)
  useEffect(() => {
    learnerService.getState().then(setLstate).catch(() => setLstate(null))
  }, [])
  const resume = lstate?.resume ?? null

  // Position facts (all located, none invented — absence renders as silence):
  const cur = resume?.current_lesson
  const pathProgress = lstate?.progress.find((p) => p.scope === "path") ?? null
  const pathIdx = lstate?.unlocks && cur?.path
    ? lstate.unlocks.findIndex((u) => u.name === cur.path!.name)
    : -1
  // C-2 orientation: destination is the learner's own chosen goal — a recorded fact.
  const goalTitle = GOALS.find((g) => g.id === user?.goal)?.title ?? null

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
        feature="Learning Journey"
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
    <div className="space-y-4 relative pb-20">
      {/* LJX Phase A — Mode 1 (Today) is the page's default landing: the mission sits
          ABOVE the journey (owner charter: "opening the roadmap lands on Today's
          Work; the full journey sits beneath it"). One planner, two renderers — the
          dashboard shows one quiet line; this is the expanded render. */}
      <MissionToday />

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
          <YourPlan />

          {/* Accordion */}
          <div className="space-y-3">
            {weeks.map((week, wIdx) => {
              const isOpen = openWeeks[week.id]
              const isLocked = week.status === "locked"
              // C-2 anticipation: the FIRST locked week is "up next" — warmer, front
              // row. Every locked week names its unlock condition (an order fact).
              const firstLockedIdx = weeks.findIndex((w) => w.status === "locked")
              const isNextLocked = isLocked && wIdx === firstLockedIdx
              const done = week.tasks.filter((t) => t.status === "completed").length
              const pct = week.tasks.length ? Math.round((done / week.tasks.length) * 100) : 0
              const eta = fmtMins(week.tasks.reduce((s, t) => s + MINS(t), 0))
              return (
                <div key={week.id} className="relative">
                  {/* Hierarchy polish (owner, 2026-08-06): the header is a WAYFINDING
                      row, not a hero — ~30% shorter so the learner reaches the lesson
                      list faster (p-4/gap-4/w-10 vs the old p-6/gap-6/w-12). */}
                  <button
                    className={`w-full flex items-center justify-between p-4 rounded-2xl relative z-10 transition-all border bg-[#18221d] ${
                      week.status === "active"
                        ? "border-primary/50 bg-primary/5 shadow-[0_0_24px_rgba(16,224,160,0.10)]"
                        : isNextLocked ? "border-primary/20" : "border-[#3a4a40]/20"
                    } ${isLocked ? "cursor-not-allowed opacity-80" : "hover:border-primary/40"}`}
                    onClick={() => !isLocked && toggleWeek(week.id)}
                  >
                    <div className="flex items-center gap-4">
                      <div className={`w-10 h-10 rounded-full flex items-center justify-center shrink-0 ${
                        week.status === "completed" ? "bg-primary/20 border border-primary/40 text-primary"
                          : week.status === "active" ? "bg-primary text-[#04261b] shadow-[0_0_20px_rgba(16,224,160,0.4)]"
                          : isNextLocked ? "bg-slate-800 text-primary/60"
                          : "bg-slate-800 text-slate-500"
                      }`}>
                        {week.status === "completed" ? <CheckCircle2 className="w-5 h-5" />
                          : week.status === "active" ? <Play className="w-4 h-4 fill-current" />
                          : <Lock className="w-4 h-4" />}
                      </div>
                      {/* min-w-0 so the clamp works inside flex; line-clamp guards old saved
                          roadmaps whose week.title still holds a whole topic paragraph. */}
                      <div className="text-left min-w-0 flex-1">
                        <span
                          className="block text-xs font-bold text-primary tracking-wider uppercase line-clamp-1"
                          title={week.title}
                        >
                          {week.title}
                        </span>
                        {/* Subtitle + eta share one line — two fewer stacked rows. */}
                        <div className="flex items-baseline gap-3 min-w-0">
                          <h4 className={`text-base font-bold truncate ${isLocked && !isNextLocked ? "text-on-surface-variant" : "text-white"}`}>{week.subtitle}</h4>
                          <span className="inline-flex items-center gap-1 text-xs text-on-surface-variant shrink-0">
                            <Clock className="w-3 h-3" /> {eta}
                          </span>
                        </div>
                        {/* Anticipation, not absence (C-2): the future names its
                            unlock condition — an order fact, nothing invented. */}
                        {isLocked && (
                          <p className={`text-xs mt-0.5 ${isNextLocked ? "text-primary/70" : "text-on-surface-variant/70"}`}>
                            {isNextLocked ? "Up next after this week" : `Unlocks after Week ${wIdx}`}
                          </p>
                        )}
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
                    /* Hierarchy polish (owner, 2026-08-06): three visual levels, so the
                       week scans as "✓ done · ▶ continue here · ○ later" without
                       reading a single row. The page answers ONE question — "what
                       should I study next?" — everything else got quieter:
                       - metadata chips ("Lesson"/"basic") deleted — they repeated on
                         every row and helped no decision; only Checkpoint keeps its
                         chip (a real differentiator);
                       - the left accent stripe now marks ONLY the current row;
                       - only the current row carries a bright CTA. Completed/future
                         rows keep quiet text actions — guided default, escape
                         available: everything stays clickable, nothing shouts. */
                    <div className="pl-4 sm:pl-16 pr-2 sm:pr-6 pt-3 space-y-2 animate-fade">
                      {week.tasks.map((task) => {
                        const isCheckpoint = task.type === "Checkpoint"
                        const isCurrent = !!task.lesson_id && task.lesson_id === resume?.next_action.lesson_id
                        const isDone = task.status === "completed"
                        return (
                          <div key={task.id}
                            className={`px-4 py-3 rounded-xl flex items-center justify-between gap-3 border bg-[#18221d] transition-all ${
                              isCurrent
                                ? "border-primary/50 bg-primary/5 border-l-4 border-l-primary"
                                : isDone
                                  ? "border-[#3a4a40]/15 opacity-60"
                                  : isCheckpoint
                                    ? "border-[#3a4a40]/20 border-l-4 border-l-amber-400/40 hover:border-primary/25"
                                    : "border-[#3a4a40]/20 hover:border-primary/25"
                            }`}>
                            <div className="flex items-center gap-3 min-w-0">
                              <button type="button" className="focus:outline-none shrink-0" onClick={() => handleToggleTask(task.id, task.status)}>
                                {isDone ? <CheckCircle2 className="w-5 h-5 text-primary/70" />
                                  : isCurrent ? <Play className="w-5 h-5 text-primary fill-current" />
                                  : <Circle className="w-5 h-5 text-slate-600 hover:text-primary transition-colors" />}
                              </button>
                              <div className="text-left min-w-0 flex items-center gap-2">
                                {/* C-4: the KIND of work, visible without opening
                                    anything — from task facts only (Q4: no fake
                                    icons; ladder-state icons arrive with their
                                    metadata). Checkpoint's chip already says it. */}
                                {!isCheckpoint && (task.lesson_id
                                  ? <BookOpen className="w-3.5 h-3.5 text-on-surface-variant/60 shrink-0" />
                                  : task.action === "mock_interview"
                                    ? <Mic className="w-3.5 h-3.5 text-on-surface-variant/60 shrink-0" />
                                    : null)}
                                <h5 className={`truncate ${isCurrent ? "text-on-surface font-semibold" : isDone ? "text-on-surface-variant font-medium" : "text-on-surface-variant font-medium"}`}>
                                  {task.title}
                                </h5>
                                {isCheckpoint && (
                                  <span className="shrink-0 px-2 py-0.5 rounded text-[10px] border bg-amber-500/10 border-amber-500/30 text-amber-300">
                                    <Swords className="w-3 h-3 inline mr-1" />Checkpoint
                                  </span>
                                )}
                              </div>
                            </div>
                            {isCurrent ? (
                              <button
                                className="shrink-0 px-4 py-2 rounded-lg text-sm bg-primary text-[#04261b] font-bold shadow-[0_4px_12px_rgba(16,224,160,0.3)] transition-all active:scale-95"
                                onClick={() => goTask(task)}
                              >
                                {JOURNEY_ACTS[resume!.next_action.act]?.cta}
                              </button>
                            ) : (
                              <button
                                className="shrink-0 px-2 py-1 text-xs text-on-surface-variant/70 hover:text-primary transition-colors"
                                onClick={() => goTask(task)}
                              >
                                {task.lesson_id ? (isDone ? "Review" : "Study")
                                  : task.action === "mock_interview" ? (isDone ? "Done" : "Start")
                                  : isDone ? "Done" : "Mark done"}
                              </button>
                            )}
                          </div>
                        )
                      })}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          {/* Level 3 done. Everything below supports the page's one question rather
              than answering it: where you stand, then the rhythm widget. Owner,
              2026-08-06 — "jo is sawal ka answer nahi deta, wo secondary hona chahiye". */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
            <h3 className="font-title-md text-[#eaf2ed] font-semibold text-base">Your Journey</h3>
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
          {/* Context STRIP (Phase C C-1/C-2, owner rulings). Page priority: Mission →
              current week (ACTION) → this strip (CONTEXT) — "context ko hero mat
              banao". Orientation first (You're in X · N paths remain before <goal>),
              then position + thin bar, then the quiet % line. Every word a recorded
              fact; the act renders NOWHERE here (one next action per screen). */}
          <section className="animate-fade px-1">
            {cur ? (
              <>
                <div className="flex items-baseline gap-3 flex-wrap">
                  <h3 className="text-on-surface text-base font-semibold truncate">
                    You&apos;re in {cur.path?.name ?? "your path"}
                  </h3>
                  {pathIdx >= 0 && lstate && (
                    <span className="text-xs text-on-surface-variant shrink-0">
                      Path {pathIdx + 1} of {lstate.unlocks.length}
                      {pathProgress && ` · Lesson ${Math.min(pathProgress.completed + 1, pathProgress.total)} of ${pathProgress.total}`}
                    </span>
                  )}
                </div>
                {pathIdx >= 0 && lstate && goalTitle && lstate.unlocks.length - (pathIdx + 1) > 0 && (
                  <p className="text-sm text-on-surface-variant mt-0.5">
                    {lstate.unlocks.length - (pathIdx + 1)} learning path{lstate.unlocks.length - (pathIdx + 1) === 1 ? "" : "s"} remain before {goalTitle}.
                  </p>
                )}
                {pathProgress && (
                  <div className="w-full max-w-xs bg-surface-container-highest rounded-full h-1.5 mt-2">
                    <div className="bg-gradient-to-r from-[#10e0a0] to-[#5eead4] h-1.5 rounded-full transition-all duration-500" style={{ width: `${pathProgress.pct}%` }} />
                  </div>
                )}
              </>
            ) : (
              <h3 className="text-on-surface text-base font-semibold">Your journey starts with the first lesson.</h3>
            )}
            <p className="text-xs text-on-surface-variant/70 mt-2 flex items-center gap-3 flex-wrap">
              <span>{[cur?.technology?.name, cur?.domain?.name].filter(Boolean).join(" ▸ ")}{cur ? " · " : ""}Overall progress {progressPercent}% · {completedTasks} of {totalTasks} tasks</span>
              {targetDate && (
                <span className="inline-flex items-center gap-1"><CalendarClock className="w-3 h-3" /> Target {targetDate}</span>
              )}
            </p>
          </section>

          {/* Phase D placement (owner ruling, 2026-08-06): "Your Rhythm" sits ABOVE
              the week list, not after 30+ weeks where no learner would ever reach it.
              Page order: Today's Mission · Your Journey · Your Rhythm (collapsed) ·
              Expandable Roadmap. It stays COLLAPSED so the active week — this page's
              one next action — is still the first thing the eye lands on below the
              context strip (golden rule). It remains an evidence viewer: facts only,
              no acts. */}
          {/* ADR 0030 S4 — the middle horizon: Mission owns today, Your Plan owns the
              next few days, the roadmap below owns the long-term map. One question each. */}
          <LearningCalendar />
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
