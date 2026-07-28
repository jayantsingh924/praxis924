"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuthStore } from "../../store/use-auth-store"
import { authService } from "../../services/auth-service"
import { contentService } from "../../services/content-service"
import { roadmapService } from "../../services/roadmap-service"
import { Technology } from "../../services/admin-service"
import {
  Target, Wrench, Repeat, Award, ArrowRight, ArrowLeft, CheckCircle2,
  User as UserIcon, Loader2, Sparkles,
} from "lucide-react"
import {
  LUCY_WELCOME, LUCY_STEP_PROMPTS, LUCY_ACK_GOAL, LUCY_ACK_EXPERIENCE,
  lucyAckTrack, lucyAckFocus, lucyAckTimeline, LUCY_COMPLETION,
} from "../../lib/lucy-voice"

const TOTAL_STEPS = 6

const GOALS = [
  { id: "interview_prep", title: "Interview Preparation", desc: "Crack technical interviews — DSA, system design & behavioral.", icon: Target },
  { id: "skill_enhancement", title: "Skill Enhancement", desc: "Go deeper in a technology you already use.", icon: Wrench },
  { id: "job_switch", title: "Job / Tech Switch", desc: "Ramp into a new stack and become job-ready.", icon: Repeat },
  { id: "certification", title: "Certification / Exam", desc: "Prepare for a certification or exam, syllabus-first.", icon: Award },
]

const EXPERIENCE = [
  { label: "Fresher", value: "fresher" },
  { label: "1–3 yrs", value: "1-3_years" },
  { label: "3–5 yrs", value: "3-5_years" },
  { label: "Senior", value: "senior" },
]

const FOCUS_BY_GOAL: Record<string, string[]> = {
  interview_prep: ["Data Structures & Algorithms", "System Design", "Behavioral", "Language Mastery"],
  skill_enhancement: ["Core Concepts", "Hands-on Projects", "Best Practices", "Advanced Topics"],
  job_switch: ["Fundamentals", "Practical Projects", "Portfolio", "Interview Readiness"],
  certification: ["Exam Syllabus", "Practice Questions", "Timed Mock Exams", "Weak-area Drills"],
}

const TIMELINES = [
  { weeks: 2, label: "2 weeks", desc: "Crash course" },
  { weeks: 4, label: "4 weeks", desc: "Balanced" },
  { weeks: 6, label: "6 weeks", desc: "Thorough" },
  { weeks: 8, label: "8 weeks", desc: "Deep dive" },
]

export default function OnboardingPage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const setUser = useAuthStore((s) => s.setUser)
  const user = useAuthStore((s) => s.user)

  const [step, setStep] = useState(1)
  // Lucy's welcome beat (ADR 0023 / S1-3): a skippable step 0 rendered before the wizard.
  // Purely presentational — the wizard's state machine below is untouched.
  const [metLucy, setMetLucy] = useState(false)
  const [goal, setGoal] = useState("")
  const [fullName, setFullName] = useState("")
  const [experience, setExperience] = useState("")
  const [technologies, setTechnologies] = useState<Technology[]>([])
  const [track, setTrack] = useState("")            // technology slug
  const [skills, setSkills] = useState<string[]>([])
  const [focus, setFocus] = useState<string[]>([])
  const [timelineWeeks, setTimelineWeeks] = useState(4)

  const [isCompleted, setIsCompleted] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!token) router.push("/login")
  }, [token, router])

  // Pre-fill from the existing profile so redoing onboarding starts from
  // current answers instead of a blank wizard.
  useEffect(() => {
    if (!user) return
    if (user.full_name) setFullName(user.full_name)
    if (user.experience_level) setExperience(user.experience_level)
    if (user.goal) setGoal(user.goal)
    if (user.learning_track) setTrack(user.learning_track)
    if (user.focus_areas) setFocus(user.focus_areas.split(",").map((s) => s.trim()).filter(Boolean))
    if (user.target_timeline_weeks) setTimelineWeeks(user.target_timeline_weeks)
    if (user.target_companies) setSkills(user.target_companies.split(",").map((s) => s.trim()).filter(Boolean))
  }, [user])

  useEffect(() => {
    contentService.listTechnologies().then(setTechnologies).catch(() => {})
  }, [])

  const trackName = technologies.find((t) => t.slug === track)?.name || track
  const focusOptions = FOCUS_BY_GOAL[goal] || FOCUS_BY_GOAL.skill_enhancement

  const toggle = (arr: string[], v: string, set: (a: string[]) => void) =>
    set(arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v])

  // Per-step gating so users can't skip required choices.
  const canContinue =
    (step === 1 && !!goal) ||
    (step === 2 && !!fullName.trim() && !!experience) ||
    (step === 3 && !!track) ||
    (step === 4 && focus.length > 0) ||
    (step === 5 && !!timelineWeeks) ||
    step === 6

  const finish = async () => {
    setLoading(true)
    setError(null)
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.updateProfile({
        full_name: fullName || user?.full_name || "Learner",
        experience_level: experience || "fresher",
        target_role: trackName ? `${trackName} Developer` : "Software Developer",
        target_companies: skills.join(", "),
        goal,
        learning_track: track,
        focus_areas: focus.join(", "),
        target_timeline_weeks: timelineWeeks,
        onboarding_completed: true,
      })
      setUser(updated, epoch)
      // Build the personalised roadmap from these answers (best-effort).
      await roadmapService.generate().catch(() => {})
      setIsCompleted(true)
    } catch (err) {
      console.error(err)
      setError("Failed to save your profile. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  const next = () => (step < TOTAL_STEPS ? setStep(step + 1) : finish())
  const prev = () => step > 1 && setStep(step - 1)

  const percent = Math.round((step / TOTAL_STEPS) * 100)

  return (
    <div className="flex flex-col min-h-screen bg-[#0f1714] text-[#eaf2ed] font-body-base">
      <header className="w-full sticky top-0 bg-[#0f1714]/40 backdrop-blur-xl border-b border-outline-variant/10 h-16 flex items-center justify-between px-gutter z-50">
        <div className="font-display-lg text-title-md font-bold text-primary">Praxis924</div>
        <div className="flex items-center gap-2 sm:gap-stack-md">
          {!isCompleted && (
            <button type="button" onClick={() => router.push("/dashboard")} disabled={loading}
              className="font-body-sm text-on-surface-variant hover:text-on-surface transition-colors disabled:opacity-40">
              Skip for now
            </button>
          )}
          <span className="hidden sm:inline font-body-sm text-on-surface-variant">Onboarding</span>
          <div className="w-10 h-10 rounded-full bg-surface-container-high flex items-center justify-center border border-outline-variant/20 shrink-0">
            <UserIcon className="w-5 h-5 text-primary" />
          </div>
        </div>
      </header>

      <main className="flex-grow flex items-center justify-center p-margin-mobile md:p-stack-lg">
        <div className="max-w-2xl w-full">
          {!isCompleted && !metLucy ? (
            /* Step 0 — Lucy's welcome (skippable; Article V honesty, no mastery claims). */
            <div className="glass-card rounded-2xl p-stack-md md:p-stack-lg shadow-2xl relative overflow-hidden animate-fade">
              <div className="relative z-10 space-y-5">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded-full bg-primary/15 border border-primary/30 flex items-center justify-center shrink-0">
                    <Sparkles className="w-6 h-6 text-primary" />
                  </div>
                  <h1 className="font-headline-lg text-2xl font-bold text-on-surface">{LUCY_WELCOME.title}</h1>
                </div>
                {LUCY_WELCOME.lines.map((line) => (
                  <p key={line} className="font-body-base text-on-surface-variant">{line}</p>
                ))}
                <div className="flex items-center justify-between pt-2 flex-wrap gap-3">
                  <button type="button" onClick={() => setMetLucy(true)}
                    className="font-body-sm text-on-surface-variant hover:text-on-surface transition-colors">
                    {LUCY_WELCOME.skip}
                  </button>
                  <button type="button" onClick={() => setMetLucy(true)}
                    className="bg-primary text-[#04261b] px-8 py-3 rounded-lg font-bold shadow-[0_4px_16px_rgba(16,224,160,0.3)] hover:opacity-90 active:scale-95 transition-all flex items-center gap-2">
                    {LUCY_WELCOME.cta} <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
              <div className="absolute -top-24 -right-24 w-48 h-48 bg-primary/20 blur-[80px] rounded-full pointer-events-none" />
            </div>
          ) : !isCompleted ? (
            <>
              {/* Progress */}
              <div className="mb-stack-lg">
                <div className="flex justify-between mb-2">
                  <span className="font-code-label text-primary uppercase tracking-wider text-xs">
                    Step {step} of {TOTAL_STEPS}
                  </span>
                  <span className="font-code-label text-on-surface-variant text-xs">{percent}%</span>
                </div>
                <div className="h-1.5 w-full bg-surface-container-high rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-[#10e0a0] to-[#5eead4] transition-all duration-300 shadow-[0_0_12px_rgba(16,224,160,0.4)]" style={{ width: `${percent}%` }} />
                </div>
              </div>

              <div className="glass-card rounded-2xl p-stack-md md:p-stack-lg shadow-2xl relative overflow-hidden">
                <div className="space-y-stack-lg relative z-10 animate-fade" key={step}>
                  {error && (
                    <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400 text-center">{error}</div>
                  )}

                  {/* Step 1: Goal */}
                  {step === 1 && (
                    <div className="space-y-6">
                      <Heading title={LUCY_STEP_PROMPTS[1].prompt} sub={LUCY_STEP_PROMPTS[1].sub} />
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        {GOALS.map((g) => {
                          const Icon = g.icon
                          const active = goal === g.id
                          return (
                            <button key={g.id} type="button" onClick={() => setGoal(g.id)}
                              className={`text-left p-4 rounded-xl border transition-all lift ${active ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest"}`}>
                              <Icon className={`w-6 h-6 mb-2 ${active ? "text-primary" : "text-on-surface-variant"}`} />
                              <h4 className="font-title-md text-on-surface font-bold">{g.title}</h4>
                              <p className="font-body-sm text-on-surface-variant mt-0.5">{g.desc}</p>
                            </button>
                          )
                        })}
                      </div>
                      {goal && LUCY_ACK_GOAL[goal] && <LucyAck text={LUCY_ACK_GOAL[goal]} />}
                    </div>
                  )}

                  {/* Step 2: Personal */}
                  {step === 2 && (
                    <div className="space-y-6">
                      <Heading title={LUCY_STEP_PROMPTS[2].prompt} sub={LUCY_STEP_PROMPTS[2].sub} />
                      <div>
                        <label className="block font-body-sm text-on-surface-variant mb-2">Full Name</label>
                        <input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="e.g. Alex Rivera"
                          className="w-full bg-surface-container-low border border-outline-variant rounded-lg px-4 py-3 text-on-surface focus:ring-2 focus:ring-primary/50 focus:border-primary outline-none transition-all" />
                      </div>
                      <div>
                        <label className="block font-body-sm text-on-surface-variant mb-2">Experience</label>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                          {EXPERIENCE.map((e) => (
                            <button key={e.value} type="button" onClick={() => setExperience(e.value)}
                              className={`px-4 py-3 rounded-lg border text-sm transition-all ${experience === e.value ? "bg-primary/20 border-primary text-primary" : "border-outline-variant hover:border-primary/50"}`}>
                              {e.label}
                            </button>
                          ))}
                        </div>
                        {experience && LUCY_ACK_EXPERIENCE[experience] && (
                          <div className="mt-3"><LucyAck text={LUCY_ACK_EXPERIENCE[experience]} /></div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Step 3: Track */}
                  {step === 3 && (
                    <div className="space-y-6">
                      <Heading title={LUCY_STEP_PROMPTS[3].prompt} sub={LUCY_STEP_PROMPTS[3].sub} />
                      {technologies.length === 0 ? (
                        <p className="text-on-surface-variant text-sm">No technologies available yet. You can still continue and pick later.</p>
                      ) : (
                        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                          {technologies.map((t) => (
                            <button key={t.id} type="button" onClick={() => setTrack(t.slug)}
                              className={`flex flex-col items-start p-4 rounded-xl border transition-all lift ${track === t.slug ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest"}`}>
                              <Sparkles className={`w-5 h-5 mb-2 ${track === t.slug ? "text-primary" : "text-on-surface-variant"}`} />
                              <span className="font-title-md text-on-surface font-semibold">{t.name}</span>
                              {t.description && <span className="font-body-sm text-on-surface-variant mt-0.5 line-clamp-2">{t.description}</span>}
                            </button>
                          ))}
                        </div>
                      )}
                      <div>
                        <label className="block font-body-sm text-on-surface-variant mb-2">Technologies you already know (optional)</label>
                        <div className="flex flex-wrap gap-2">
                          {["Python", "Django", "FastAPI", "SQL", "Docker", "JavaScript", "React"].map((s) => (
                            <button key={s} type="button" onClick={() => toggle(skills, s, setSkills)}
                              className={`px-3 py-1.5 rounded-full border text-sm transition-all ${skills.includes(s) ? "bg-primary/15 border-primary text-primary" : "border-outline-variant text-on-surface-variant hover:border-primary/40"}`}>
                              {s}
                            </button>
                          ))}
                        </div>
                      </div>
                      {track && <LucyAck text={lucyAckTrack(trackName)} />}
                    </div>
                  )}

                  {/* Step 4: Focus */}
                  {step === 4 && (
                    <div className="space-y-6">
                      <Heading title={LUCY_STEP_PROMPTS[4].prompt} sub={LUCY_STEP_PROMPTS[4].sub} />
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        {focusOptions.map((f) => (
                          <button key={f} type="button" onClick={() => toggle(focus, f, setFocus)}
                            className={`flex items-center gap-3 p-4 rounded-xl border text-left transition-all ${focus.includes(f) ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest"}`}>
                            <span className={`w-5 h-5 rounded-md border grid place-items-center shrink-0 ${focus.includes(f) ? "bg-primary border-primary" : "border-outline-variant"}`}>
                              {focus.includes(f) && <CheckCircle2 className="w-4 h-4 text-[#04261b]" />}
                            </span>
                            <span className="font-body-base text-on-surface">{f}</span>
                          </button>
                        ))}
                      </div>
                      {focus.length > 0 && <LucyAck text={lucyAckFocus(focus.length)} />}
                    </div>
                  )}

                  {/* Step 5: Timeline */}
                  {step === 5 && (
                    <div className="space-y-6">
                      <Heading title={LUCY_STEP_PROMPTS[5].prompt} sub={LUCY_STEP_PROMPTS[5].sub} />
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        {TIMELINES.map((t) => (
                          <button key={t.weeks} type="button" onClick={() => setTimelineWeeks(t.weeks)}
                            className={`p-4 rounded-xl border text-center transition-all lift ${timelineWeeks === t.weeks ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest"}`}>
                            <div className={`text-2xl font-bold ${timelineWeeks === t.weeks ? "text-primary" : "text-on-surface"}`}>{t.weeks}</div>
                            <div className="font-body-sm text-on-surface">{t.label}</div>
                            <div className="font-body-sm text-on-surface-variant text-xs">{t.desc}</div>
                          </button>
                        ))}
                      </div>
                      {timelineWeeks > 0 && <LucyAck text={lucyAckTimeline(timelineWeeks)} />}
                    </div>
                  )}

                  {/* Step 6: Review */}
                  {step === 6 && (
                    <div className="space-y-6">
                      <Heading title={LUCY_STEP_PROMPTS[6].prompt} sub={LUCY_STEP_PROMPTS[6].sub} />
                      <div className="space-y-2">
                        <Row label="Goal" value={GOALS.find((g) => g.id === goal)?.title || "—"} />
                        <Row label="Name" value={fullName || "—"} />
                        <Row label="Experience" value={EXPERIENCE.find((e) => e.value === experience)?.label || "—"} />
                        <Row label="Track" value={trackName || "—"} />
                        <Row label="Focus" value={focus.join(", ") || "—"} />
                        <Row label="Timeline" value={`${timelineWeeks} weeks`} />
                        {skills.length > 0 && <Row label="Known" value={skills.join(", ")} />}
                      </div>
                    </div>
                  )}

                  {/* Nav */}
                  <div className="flex items-center justify-between pt-stack-md border-t border-outline-variant/10">
                    <button onClick={prev} type="button" disabled={loading}
                      className={`${step === 1 ? "invisible" : ""} px-5 py-3 rounded-lg text-on-surface-variant hover:text-on-surface transition-colors flex items-center gap-2`}>
                      <ArrowLeft className="w-4 h-4" /> Back
                    </button>
                    <button onClick={next} type="button" disabled={loading || !canContinue}
                      className="bg-primary text-[#04261b] px-8 py-3 rounded-lg font-bold shadow-[0_4px_16px_rgba(16,224,160,0.3)] hover:opacity-90 active:scale-95 transition-all flex items-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed">
                      {loading ? (
                        <><Loader2 className="w-4 h-4 animate-spin" /> Building…</>
                      ) : step === TOTAL_STEPS ? (
                        <>Complete Setup <CheckCircle2 className="w-4 h-4" /></>
                      ) : (
                        <>Continue <ArrowRight className="w-4 h-4" /></>
                      )}
                    </button>
                  </div>
                </div>

                <div className="absolute -top-24 -right-24 w-48 h-48 bg-primary/20 blur-[80px] rounded-full pointer-events-none" />
                <div className="absolute -bottom-24 -left-24 w-48 h-48 bg-[#10e0a0]/10 blur-[80px] rounded-full pointer-events-none" />
              </div>
            </>
          ) : (
            <div className="glass-card rounded-2xl p-stack-lg shadow-2xl text-center py-stack-lg animate-rise">
              <div className="w-20 h-20 bg-primary/20 text-primary rounded-full flex items-center justify-center mx-auto mb-6">
                <CheckCircle2 className="w-12 h-12" />
              </div>
              <h2 className="font-display-lg text-headline-lg text-on-surface mb-2">{LUCY_COMPLETION.title}</h2>
              <p className="font-body-base text-on-surface-variant mb-stack-lg max-w-sm mx-auto">
                {LUCY_COMPLETION.body}
              </p>
              <button type="button" onClick={() => router.push("/dashboard")}
                className="bg-primary text-[#04261b] px-10 py-4 rounded-xl font-bold shadow-[0_8px_24px_rgba(16,224,160,0.4)] active:scale-95 transition-all">
                {LUCY_COMPLETION.cta}
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  )
}

/* Lucy asks; the wizard collects (S1-1: skin only). The mark matches lucy-presence.tsx
   so she is recognisably the same mentor on every surface. */
function Heading({ title, sub }: { title: string; sub: string }) {
  return (
    <div className="flex items-start gap-3">
      <div className="shrink-0 w-9 h-9 rounded-full bg-primary/15 border border-primary/30 flex items-center justify-center mt-0.5">
        <Sparkles className="w-4 h-4 text-primary" />
      </div>
      <div>
        <h1 className="font-headline-lg text-2xl font-bold text-on-surface mb-1">{title}</h1>
        <p className="font-body-base text-on-surface-variant">{sub}</p>
      </div>
    </div>
  )
}

/* Lucy's one-line acknowledgment of a selection — deterministic, keyed on the value. */
function LucyAck({ text }: { text: string }) {
  return (
    <p className="flex items-start gap-2 text-sm text-primary/90 bg-primary/5 border border-primary/15 rounded-lg px-3 py-2 animate-fade">
      <Sparkles className="w-3.5 h-3.5 shrink-0 mt-0.5" />
      <span>{text}</span>
    </p>
  )
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4 bg-surface-container-lowest border border-outline-variant/20 rounded-lg px-4 py-3">
      <span className="font-code-label text-xs uppercase tracking-wider text-on-surface-variant">{label}</span>
      <span className="font-body-base text-on-surface text-right">{value}</span>
    </div>
  )
}
