"use client"

import { useState, useEffect, useMemo, useCallback } from "react"
import { useRouter } from "next/navigation"
import { useAuthStore } from "../../../store/use-auth-store"
import { roadmapService, RoadmapWeek as Week } from "../../../services/roadmap-service"
import { learnerService, LearnerState, LearnerPlan } from "../../../services/learner-service"
import { authService } from "../../../services/auth-service"
import { contentService } from "../../../services/content-service"
import { Technology } from "../../../services/admin-service"
import {
  // Loader2: the `mounted` hydration gate (PR #8).
  CheckCircle2, Loader2, ArrowRight, X, Target, Wrench, Repeat, Award, Map, RefreshCw,
} from "lucide-react"
import { GuestWall } from "../../../components/guest-wall"
import { JourneyStory } from "../../../components/journey-story"
import { mentorService, Mission } from "../../../services/mentor-service"
import { LearningCalendar } from "../../../components/learning-calendar"
import { JourneyExplorer } from "../../../components/journey-explorer"
import { ExplorerSkeleton, ExplorerEmpty, ExplorerError, StoryUnavailable } from "../../../components/journey-states"
import { buildExplorer, explorerTotals, remainingWeeks, PathNode } from "../../../lib/journey-explorer-model"
import { CalendarDay } from "../../../services/progress-service"
import { goalPathService, GoalPath } from "../../../services/goal-path-service"
import { GoalPreparationRoadmap } from "../../../components/goal-preparation-roadmap"

const GOALS = [
  { id: "interview_prep", title: "Interview Prep", icon: Target },
  { id: "skill_enhancement", title: "Skill Enhancement", icon: Wrench },
  { id: "job_switch", title: "Job / Tech Switch", icon: Repeat },
  { id: "certification", title: "Certification", icon: Award },
]
const TIMELINES = [2, 4, 6, 8]

export default function RoadmapPage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const user = useAuthStore((s) => s.user)
  const setUser = useAuthStore((s) => s.setUser)

  const [weeks, setWeeks] = useState<Week[]>([])
  const [loading, setLoading] = useState(true)
  // Two failures, two owners. `error` is the road failing to load and is reported by
  // the explorer, in the place it happened. `actionError` is a Rebuild/Customize
  // failing and belongs at the top, next to the buttons that caused it. Sharing one
  // banner meant a single failed fetch shouted twice on the same screen.
  const [error, setError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  // useAuthStore reads localStorage synchronously at store-creation time, so the
  // server (no window/localStorage) renders the GuestWall branch below, while the
  // client's very first paint already knows the real token and renders the real
  // page — a hydration mismatch (React #418). `mounted` is false on BOTH the
  // server render and the client's first hydration pass, so both sides emit the
  // same spinner; the real UI arrives a moment later as an ordinary
  // post-hydration update. Same pattern and same reason as (dashboard)/layout.tsx.
  const [mounted, setMounted] = useState(false)
  const [goalPath, setGoalPath] = useState<GoalPath | null>(null)
  const [goalPathLoading, setGoalPathLoading] = useState(true)
  useEffect(() => { setMounted(true) }, [])
  useEffect(() => {
    if (!token) { setGoalPathLoading(false); return }
    goalPathService.current().then(setGoalPath).catch(() => setGoalPath(null)).finally(() => setGoalPathLoading(false))
  }, [token])

  // Customize-path modal
  const [showModal, setShowModal] = useState(false)
  const [technologies, setTechnologies] = useState<Technology[]>([])
  const [mGoal, setMGoal] = useState("")
  const [mTrack, setMTrack] = useState("")
  const [mWeeks, setMWeeks] = useState(4)
  const [saving, setSaving] = useState(false)
  const [regenerating, setRegenerating] = useState(false)
  const [regenDone, setRegenDone] = useState(false)

  // The week list is retired (the journey renders paths); the roadmap payload is
  // still fetched here because it carries the explorer's lessons and unlock state,
  // and because Rebuild/Customize own that flow.
  const loadRoadmap = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setWeeks(await roadmapService.get())
    } catch {
      setError("Failed to load your learning roadmap.")
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!token) return   // guest — GuestWall renders below, no redirect
    loadRoadmap()
  }, [token, loadRoadmap])

  // Rebuild the roadmap from the learner's current profile (no modal needed).
  const regenerate = async () => {
    setRegenerating(true)
    setRegenDone(false)
    setActionError(null)
    try {
      setWeeks(await roadmapService.generate())
      // Confirm the action even when the rebuilt plan is identical.
      setRegenDone(true)
      setTimeout(() => setRegenDone(false), 4000)
    } catch {
      setActionError("Failed to regenerate your roadmap.")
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
    setActionError(null)
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.updateProfile({
        goal: mGoal,
        learning_track: mTrack,
        target_timeline_weeks: mWeeks,
      })
      setUser(updated, epoch)
      setWeeks(await roadmapService.generate())
      setShowModal(false)
    } catch {
      setActionError("Failed to generate new path.")
    } finally {
      setSaving(false)
    }
  }





  // Phase B: one read (/learner/state) carries Resume + path progress + the ordered
  // unlocks list — everything the position card states, all canonical (D7: this page
  // derives nothing). `resume` keeps highlighting the Authority's task row below.
  const [lstate, setLstate] = useState<LearnerState | null>(null)
  const [mission, setMission] = useState<Mission | null>(null)
  // The 7-day projection (ADR 0030): answers "what happens tomorrow" and supplies the
  // observed pace behind "how long remains". Failure is silence, never a guess.
  const [schedule, setSchedule] = useState<LearnerPlan | null>(null)
  const [focusSlug, setFocusSlug] = useState<string | null>(null)
  // Distinguish "still loading" from "loaded and failed". A single null meant the page
  // spun forever on a failed read, which reads to the learner as a hang rather than an
  // error they can retry.
  const [stateFailed, setStateFailed] = useState(false)

  const loadStory = useCallback(() => {
    setStateFailed(false)
    learnerService.getState().then(setLstate).catch(() => { setLstate(null); setStateFailed(true) })
    // The chapter's Today steps — narrative lines from the mission (ADR 0031 Am.1).
    mentorService.mission().then(setMission).catch(() => setMission(null))
    learnerService.getPlan().then(setSchedule).catch(() => setSchedule(null))
  }, [])
  useEffect(() => { loadStory() }, [loadStory])

  // Fold 2's model. Built from /roadmap (lessons + the backend's own unlock state) and
  // the Learner State Model (order + owner-authored identity lines) — neither is
  // re-derived here.
  const explorer: PathNode[] = useMemo(
    () => buildExplorer(weeks, lstate?.journey ?? [], lstate?.resume?.current_lesson?.path?.name ?? null),
    [weeks, lstate],
  )
  const totals = useMemo(() => explorerTotals(explorer), [explorer])
  // "Has a road" means LESSONS, not rows. With /roadmap unavailable the model still
  // yields one node per journey stop (order and identity survive without it), so a
  // row count would report four paths and "0 of 0 lessons" — a claim about the learner
  // built entirely out of a failed request.
  const hasRoad = useMemo(() => explorer.some((n) => n.total > 0), [explorer])
  const weeksLeft = remainingWeeks(
    totals.remaining,
    schedule?.pace?.lessons_per_active_week ?? 0,
    schedule?.confidence ?? "warming_up",
  )
  const tomorrow = useMemo(() => (schedule?.days ?? []).find((d) => !d.is_today && d.items.length > 0), [schedule])

  /**
   * Calendar → explorer (ADR 0031 Am.3 R2). The calendar payload carries titles, not
   * ids, so a day is matched to a path by lesson title. Titles are unique within a
   * track; an unmatched day simply does nothing rather than jumping somewhere wrong.
   */
  const onDaySelected = useCallback((day: CalendarDay) => {
    const titles = [...(day.completed_titles ?? []), ...(day.review_titles ?? [])]
    for (const title of titles) {
      const hit = explorer.find((p) => p.lessons.some((l) => l.title === title))
      if (hit) { setFocusSlug(hit.slug); setAnnounce(`Showing ${hit.name} on your road.`); return }
    }
    // A day whose work is not in this track finds nothing. Say so rather than
    // scrolling somewhere arbitrary, which would look like a bug.
    setAnnounce("That day's work isn't part of this track.")
  }, [explorer])

  // Screen-reader announcement for the calendar's navigation. The scroll and the
  // reveal are visual-only; without this, selecting a day is silent to a screen reader.
  const [announce, setAnnounce] = useState("")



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

  if (goalPathLoading) {
    return <div className="flex justify-center py-20" role="status" aria-label="Loading your goal"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
  }

  if (goalPath?.source_type === "jd") {
    return <GoalPreparationRoadmap goal={goalPath} />
  }

  return (
    <div className="relative pb-24 pt-2">
      {/* Calendar navigation is visual — scroll and reveal. This is the only way a
          screen-reader user learns that selecting a day did anything. */}
      <p aria-live="polite" className="sr-only">{announce}</p>
      {actionError && (
        <div role="alert" className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400 text-center mb-6">
          {actionError}
        </div>
      )}
      {regenDone && (
        <div role="status" className="rounded-lg bg-primary/10 border border-primary/30 p-3 text-sm text-primary text-center flex items-center justify-center gap-2 animate-fade mb-6">
          <CheckCircle2 className="w-4 h-4" /> Your journey was rebuilt from your latest profile.
        </div>
      )}

      <p className="text-[11px] tracking-[0.24em] uppercase text-on-surface-variant/70 mb-12">Your journey</p>

      {stateFailed ? (
        <StoryUnavailable onRetry={loadStory} />
      ) : !lstate ? (
        <div className="flex justify-center py-24" role="status" aria-label="Loading your journey">
          <Loader2 className="w-6 h-6 animate-spin text-primary" aria-hidden />
        </div>
      ) : (
        <>
          {/* ── FOLD 1 — the story. CL-1..CL-7 govern here, and only here. ───── */}
          <JourneyStory lstate={lstate} mission={mission} />

          {/* ── FOLD 2 — the whole road. Exhaustive on purpose (Am.3 R4). ───── */}
          <div className="mt-24 pt-10 border-t border-outline-variant/15 lg:grid lg:grid-cols-[minmax(0,1fr)_268px] lg:gap-12 lg:items-start">
            <div className="min-w-0">
              <div className="flex items-baseline justify-between gap-4 flex-wrap mb-1">
                <h2 className="font-narrative text-[22px] text-on-surface m-0">The whole journey</h2>
                {hasRoad && (
                  <p className="text-[12px] text-on-surface-variant/60 tabular-nums">
                    {totals.done} of {totals.total} lessons
                    {weeksLeft !== null && <> · about {weeksLeft} {weeksLeft === 1 ? "week" : "weeks"} left</>}
                  </p>
                )}
              </div>
              {/* Silence, not a guess: with too little history there is no observable
                  pace, and a confident "5 weeks left" built on three days would be
                  invented (Article V / JS-9). */}
              {hasRoad && weeksLeft === null && totals.remaining > 0 && (
                <p className="text-[12px] text-on-surface-variant/45 mb-5">
                  {totals.remaining} lessons remain. Your pace is still settling, so there is no honest estimate yet.
                </p>
              )}
              {weeksLeft !== null && <div className="mb-5" />}

              {loading && !hasRoad ? (
                <ExplorerSkeleton />
              ) : error && !hasRoad ? (
                <ExplorerError onRetry={loadRoadmap} busy={loading} />
              ) : !hasRoad ? (
                <ExplorerEmpty onBuild={regenerate} busy={regenerating} />
              ) : (
                <JourneyExplorer nodes={explorer} focusSlug={focusSlug} onFocusHandled={() => setFocusSlug(null)} />
              )}
            </div>

            {/* Right rail: time. The calendar navigates the explorer (Am.3 R2); it
                still owns no CTA, so the page keeps exactly one. */}
            <aside data-journey-rail className="mt-12 lg:mt-0 lg:sticky lg:top-24 space-y-6">
              {tomorrow && (
                <div>
                  <p className="text-[10px] tracking-[0.22em] uppercase text-on-surface-variant/60 mb-2">Next up</p>
                  <p className="text-[13px] text-on-surface/85 leading-relaxed">
                    {new Date(tomorrow.date + "T00:00:00").toLocaleDateString(undefined, { weekday: "long" })}:{" "}
                    {tomorrow.items[0].title}
                    {tomorrow.items.length > 1 && (
                      <span className="text-on-surface-variant/55"> +{tomorrow.items.length - 1} more</span>
                    )}
                  </p>
                </div>
              )}
              <LearningCalendar onDaySelected={onDaySelected} />
            </aside>
          </div>
        </>
      )}

      {/* Utility, deliberately last and quiet — these manage the journey, they are
          not part of reading it. */}
      <div className="mt-20 pt-6 border-t border-outline-variant/15 flex items-center gap-5">
        <button
          className="inline-flex items-center gap-2 text-xs text-on-surface-variant/70 hover:text-on-surface transition-colors disabled:opacity-40"
          onClick={regenerate} disabled={loading || regenerating || saving} aria-busy={regenerating}
        >
          <RefreshCw className={`w-3.5 h-3.5 ${regenerating ? "animate-spin" : ""}`} />
          {regenerating ? "Rebuilding…" : "Rebuild journey"}
        </button>
        <button
          className="text-xs text-on-surface-variant/70 hover:text-on-surface transition-colors disabled:opacity-40"
          onClick={openCustomize} disabled={loading || regenerating}
        >
          Customize
        </button>
      </div>

      {/* Customize-path modal */}
      {showModal && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade" onClick={() => !saving && setShowModal(false)}>
          {/* max-h + internal scroll: with many track chips (or a short/keyboard-
              shrunk phone viewport) the stack outgrows the screen — without this
              the fixed wrapper clips it and the Generate button is unreachable. */}
          <div className="w-full max-w-lg max-h-[90vh] overflow-y-auto bg-surface-container-low border border-outline-variant/40 rounded-2xl shadow-2xl p-6 space-y-5 animate-rise" onClick={(e) => e.stopPropagation()}>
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

            <div className="flex items-center justify-between pt-2 border-t border-outline-variant/20">
              <p className="text-xs text-on-surface-variant max-w-[60%]">Rebuilds your plan. Lesson progress is preserved.</p>
              <button onClick={confirmCustomize} disabled={saving || !mGoal || !mTrack}
                className="inline-flex items-center gap-2 bg-primary text-on-primary font-bold px-5 py-2.5 rounded-lg disabled:opacity-40 active:scale-95 transition-all">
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
