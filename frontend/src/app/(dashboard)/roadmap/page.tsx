"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuthStore } from "../../../store/use-auth-store"
import { roadmapService, RoadmapWeek as Week } from "../../../services/roadmap-service"
import { learnerService, LearnerState } from "../../../services/learner-service"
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

  // The week list is retired (the journey renders paths); the roadmap payload is
  // still generated/refreshed here because Rebuild/Customize own that flow.
  const applyWeeks = (data: Week[]) => setWeeks(data)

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





  // Phase B: one read (/learner/state) carries Resume + path progress + the ordered
  // unlocks list — everything the position card states, all canonical (D7: this page
  // derives nothing). `resume` keeps highlighting the Authority's task row below.
  const [lstate, setLstate] = useState<LearnerState | null>(null)
  const [mission, setMission] = useState<Mission | null>(null)
  useEffect(() => {
    learnerService.getState().then(setLstate).catch(() => setLstate(null))
    // The chapter's Today steps — narrative lines from the mission (ADR 0031 Am.1).
    mentorService.mission().then(setMission).catch(() => setMission(null))
  }, [])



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
    <div className="relative pb-24 pt-2">
      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400 text-center mb-6">{error}</div>
      )}
      {regenDone && (
        <div role="status" className="rounded-lg bg-primary/10 border border-primary/30 p-3 text-sm text-primary text-center flex items-center justify-center gap-2 animate-fade mb-6">
          <CheckCircle2 className="w-4 h-4" /> Your journey was rebuilt from your latest profile.
        </div>
      )}

      <p className="text-[11px] tracking-[0.24em] uppercase text-on-surface-variant/70 mb-12">Your journey</p>

      {(loading && weeks.length === 0) || !lstate ? (
        <div className="flex justify-center py-24"><Loader2 className="w-6 h-6 animate-spin text-primary" /></div>
      ) : (
        <JourneyStory lstate={lstate} mission={mission} />
      )}

      {/* Utility, deliberately last and quiet — these manage the journey, they are
          not part of reading it. */}
      <div className="mt-20 pt-6 border-t border-[#3a4a40]/15 flex items-center gap-5">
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
