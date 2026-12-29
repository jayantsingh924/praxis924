/*
 * Praxis924 — onboarding: Lucy's first conversation with the learner.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * ARCHITECTURE PASS (owner, 2026-07-30) — this is deliberately NOT a wizard:
 *
 *  - THREE questions (goal, track, experience), not six. Mentor OS's philosophy is
 *    "I learn from evidence", and a six-screen interrogation up front contradicts the
 *    product's own opening claim. Focus areas, timeline, known tech and name are all
 *    learnable later from behaviour or the profile — they are pre-filled if present
 *    and never asked here.
 *  - NO wizard chrome: no "Step X of Y", no percentage, no progress bar. A soft
 *    "Getting to know you" label with three dots is the only progress cue.
 *  - NO summary/review screen. The learner just said these things; reading them back
 *    as a record is a form's habit, not a conversation's.
 *  - ONE speaker per screen. Where Lucy is present (goal, track), SHE asks the
 *    question and her line becomes the acknowledgment when the learner answers —
 *    the card only holds options. The experience step is a plain question with no
 *    Lucy, so she stays meaningful instead of a mascot stapled to every screen.
 *  - Onboarding chrome is silent: no "Skip for now", no profile icon, quiet wordmark.
 *    The relationship is starting; the app stays out of the room.
 *  - The completion screen is Lucy's celebration beat (`setup_complete` — the one
 *    sanctioned celebration without a capability gate, presence map §1).
 */
"use client"

import { useState, useEffect, useRef } from "react"
import { useRouter } from "next/navigation"
import { LucyExpression } from "@/domains/mentor/components/lucy-expression"
import { BetaBanner } from "@/shared/layout/beta-banner"
import { expressionFor } from "@/domains/mentor/lib/lucy-presence-map"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { authService } from "@/domains/identity/api/auth-service"
import { goalPathService } from "@/domains/learning/api/goal-path-service"
import { contentService } from "@/domains/curriculum/api/content-service"
import { Technology } from "@/domains/curriculum/types"
import {
  Target, Wrench, Repeat, Award, ArrowRight, ArrowLeft, CheckCircle2, Loader2, Sparkles, RotateCcw,
} from "lucide-react"
import {
  LUCY_WELCOME, LUCY_ONBOARDING, LUCY_ACK_GOAL, lucyAckTrack, LUCY_COMPLETION,
  LUCY_COMMITMENT, ONBOARDING_PENDING,
} from "@/domains/mentor/lib/lucy-voice"
import { NEEDS_TARGET_TEXT, NEEDS_TRACK, lastStepFor, resumeStep, stepsFor } from "./onboarding-steps"

/**
 * FOUR questions since 2026-08-02, not three.
 *
 * The 2026-07-30 pass froze "three questions, not six" — but three was the IMPLEMENTATION
 * of an objective, and the objective was *no onboarding fatigue*. Weekly commitment is now
 * required (owner ruling Q1) because it is the strongest personalisation input: without it
 * the daily plan and the roadmap estimate are both guesses. Fatigue is answered instead by
 * things three-questions could not do — every answer persists the moment it is given, and
 * a returning learner resumes at the question they had not reached.
 *
 * Freeze the philosophy, not the number.
 */
/** R5 — bands, not hours. The Roadmap Service derives an estimate from the band; the
 *  learner never states a completion date they could not possibly know. */
const COMMITMENT = [
  { value: "2_3_hrs", label: "2–3 hrs", sub: "a week" },
  { value: "4_6_hrs", label: "4–6 hrs", sub: "a week" },
  { value: "7_10_hrs", label: "7–10 hrs", sub: "a week" },
  { value: "10_plus_hrs", label: "10+ hrs", sub: "a week" },
]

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

export default function OnboardingPage() {
  const router = useRouter()
  const token = useAuthStore((s) => s.token)
  const setUser = useAuthStore((s) => s.setUser)
  const user = useAuthStore((s) => s.user)

  const [step, setStep] = useState(1)
  // Lucy's welcome beat (ADR 0023 / S1-3): a skippable step 0 rendered before the questions.
  const [metLucy, setMetLucy] = useState(false)
  // Language choice (English/Hindi feature) — deliberately NOT one of the four
  // required facts (STEP_OF_FACT in ./onboarding-steps): it's presentation-only, so
  // it never blocks resume/completion and never gets a progress dot. Shown once
  // per onboarding pass, right after Lucy's welcome.
  const [languageConfirmed, setLanguageConfirmed] = useState(false)
  const [language, setLanguage] = useState<"en" | "hi">("en")
  const [goal, setGoal] = useState("")
  const [experience, setExperience] = useState("")
  const [technologies, setTechnologies] = useState<Technology[]>([])
  const [track, setTrack] = useState("")            // technology slug
  const [commitment, setCommitment] = useState("")  // weekly band (R5)

  // Not asked here (architecture pass) — pre-filled from the profile so redoing
  // onboarding never wipes previously-set values, and learnable later otherwise.
  const [fullName, setFullName] = useState("")
  const [focus, setFocus] = useState<string[]>([])
  const [skills, setSkills] = useState<string[]>([])
  const [targetText, setTargetText] = useState("")
  const [journeyError, setJourneyError] = useState<string | null>(null)

  const [isCompleted, setIsCompleted] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!token) router.push("/login")
  }, [token, router])

  useEffect(() => {
    if (!user) return
    if (user.full_name) setFullName(user.full_name)
    if (user.experience_level) setExperience(user.experience_level)
    if (user.goal) setGoal(user.goal)
    if (user.learning_track) setTrack(user.learning_track)
    if (user.focus_areas) setFocus(user.focus_areas.split(",").map((s) => s.trim()).filter(Boolean))
    if (user.weekly_commitment) setCommitment(user.weekly_commitment)
    if (user.target_companies) setSkills(user.target_companies.split(",").map((s) => s.trim()).filter(Boolean))
    if (user.preferred_language) setLanguage(user.preferred_language)
    // D9: screens already passed stay passed across a refresh.
    if (user.onboarding_progress?.welcome_seen) setMetLucy(true)
    if (user.onboarding_progress?.language_confirmed) setLanguageConfirmed(true)
  }, [user])

  // D9: restore the target draft ONCE, on arrival. Re-applying it on every profile update
  // would overwrite what the learner is typing with the last saved copy. Read it from the
  // server, not the store: on a refresh the store first holds the copy persisted before the
  // draft was saved, and restoring from that once left the field empty (walkthrough 10.3).
  const draftRestored = useRef(false)
  useEffect(() => {
    if (draftRestored.current || !token) return
    draftRestored.current = true
    authService.getProfile().then((fresh) => {
      const draft = fresh.onboarding_progress?.target_text_draft
      if (draft) setTargetText((cur) => cur || draft)
    }).catch(() => {})
  }, [token])

  useEffect(() => {
    // D10: only tracks with enough published lessons; the server owns the threshold.
    contentService.listTechnologies({ eligibleFor: "onboarding" }).then(setTechnologies).catch(() => {})
  }, [])

  // D9: save the pasted JD/syllabus as a draft, so a refresh or a closed tab loses nothing.
  // Silent: a failed draft save must not show an error on a screen the learner is typing in.
  const DRAFT_MIN = 40
  const DRAFT_MAX = 20000
  const lastSavedDraft = useRef<string | null>(null)
  const saveDraft = async (text: string) => {
    const t = text.slice(0, DRAFT_MAX)
    if (t.trim().length < DRAFT_MIN || t === lastSavedDraft.current) return
    lastSavedDraft.current = t
    try {
      await authService.updateProfile({ onboarding_progress: { target_text_draft: t } })
    } catch {
      lastSavedDraft.current = null
    }
  }
  useEffect(() => {
    if (step !== 5) return
    const id = setTimeout(() => { void saveDraft(targetText) }, 1500)
    return () => clearTimeout(id)
  }, [targetText, step])

  // 7.4: this learner's own steps. A technology goal ends at commitment (4); a role or exam
  // goal asks for the target text (5); only a technology goal asks for a track (2).
  const mySteps = stepsFor(goal)
  const lastStep = lastStepFor(goal)

  const trackName = technologies.find((t) => t.slug === track)?.name || track

  /**
   * ONE ANSWER IS ONE WRITE (contract §4). The write IS the act, so it happens when the
   * learner decides — not batched at the end.
   *
   * Runtime-confirmed before this change: a learner who answered the goal question and
   * left had told the product something and the product kept nothing. That is not a form
   * being abandoned; it is a decision being discarded.
   *
   * `saveError` is per-answer on purpose. The old terminal PATCH had exactly ONE error
   * surface; per-answer writes have N, and swallowing any of them recreates the original
   * defect with extra steps — so a failed write is shown on the question that failed and
   * the answer stays selected for retry.
   */
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)

  const persist = async (patch: Record<string, unknown>) => {
    const epoch = useAuthStore.getState().authEpoch
    setSaving(true)
    setSaveError(null)
    try {
      const updated = await authService.updateProfile(patch)
      setUser(updated, epoch)
      return true
    } catch {
      setSaveError(LUCY_ONBOARDING.saveFailed)
      return false
    } finally {
      setSaving(false)
    }
  }

  const canContinue =
    (step === 1 && !!goal) ||
    (step === 2 && (!NEEDS_TRACK.has(goal) || !!track)) ||
    (step === 3 && !!experience) ||
    (step === 4 && !!commitment) ||
    // Step 5: a JD/syllabus is required to compute a role or certification journey; a
    // technology journey has everything it needs already.
    (step === 5 && (!NEEDS_TARGET_TEXT.has(goal) || targetText.trim().length >= DRAFT_MIN))

  /**
   * RESUME, not restart (owner ruling Q3). The server says which facts are missing; this
   * opens at the first one. The page must NEVER derive that itself from
   * `goal && track && …` — a second derivation of "how far along are they" is precisely
   * the duplicate-authority defect this project spent an entire arc removing.
   *
   * ARRIVAL ONLY, and the ref is what makes that true. This effect was keyed on
   * `onboarding_state.state`, which is DERIVED and therefore changes as the learner
   * answers — so it re-fired mid-session and moved the step out from under them. Answering
   * the goal jumped straight past its own Continue, and pressing Back to revise an earlier
   * answer threw the learner forward again the moment they changed it, which makes Back
   * useless and contradicts the editable-answers ruling. The comment already claimed
   * "only on the first profile load"; only the dependency array disagreed.
   */
  const resumedRef = useRef(false)
  useEffect(() => {
    if (resumedRef.current || !user?.onboarding_state) return
    // Latch on the FIRST state we ever observe, including `not_started`. Latching only
    // when there is something to resume to is not "arrival": a brand-new learner arrives
    // at `not_started`, the effect declines to act, and then the very next state change —
    // caused by them answering question one — counts as their arrival and jumps them to
    // question two. Arrival is when we first learn where they stand, not when that
    // knowledge first happens to be actionable.
    resumedRef.current = true
    const { state, missing } = user.onboarding_state
    // 7.3: a learner whose journey is already built has nothing to do here. Profile's
    // "redo onboarding" resets the state to not_started first, so that path never lands here.
    if (state === "ready") { router.replace("/goal"); return }
    if (state === "not_started") return
    const target = resumeStep(state, missing, user.goal ?? "")
    if (target) setStep(target)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.onboarding_state?.state])

  /** `context_complete` = every answer in, roadmap not yet confirmed. `ready` = confirmed.
   *  Only `ready` licenses the celebration (R3). */
  const obState = user?.onboarding_state?.state
  const [roadmapFailed, setRoadmapFailed] = useState(false)

  /**
   * Build the roadmap and OBSERVE the outcome. It used to be
   * `roadmapService.generate().catch(() => {})` — fire-and-forget — so a failure still
   * produced the celebration screen and Lucy saying "now I know where to start" over
   * nothing at all.
   */
  /** Onboarding's answer must START the journey. Before this, a learner finished onboarding
   *  with profile facts and then had to discover `/goal` on their own to get one. The goal is
   *  created through the SAME engine `/goal` uses — no second journey system. */
  const buildJourney = async () => {
    setJourneyError(null)
    try {
      await goalPathService.createFromIntent({
        goal_type: goal,
        title: undefined,
        source_text: NEEDS_TARGET_TEXT.has(goal) ? targetText.trim() : undefined,
        technology_slug: NEEDS_TARGET_TEXT.has(goal) ? undefined : track,
      })
      // D9: the draft did its job once the goal holds the text. Clearing it is best-effort.
      if (NEEDS_TARGET_TEXT.has(goal)) {
        lastSavedDraft.current = ""
        authService.updateProfile({ onboarding_progress: { target_text_draft: "" } }).catch(() => {})
      }
    } catch (err) {
      // Non-fatal: the profile is saved and the learner is not trapped. They can set the
      // goal from /goal, and the honest message says so.
      setJourneyError("We saved your answers, but could not build your journey yet. You can add your goal from My Goal.")
    }
  }

  // 6.5: which step of the build is running, named for the learner. The intent call is ONE
  // request, so the second label follows a short timer — it names the work the server does
  // after reading (matching to lessons), never a result it has not returned.
  const [stage, setStage] = useState<string | null>(null)
  const stageTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  useEffect(() => () => { if (stageTimer.current) clearTimeout(stageTimer.current) }, [])
  const startBuildStages = () => {
    const first = goal === "certification" ? ONBOARDING_PENDING.stageReadingSyllabus
      : NEEDS_TARGET_TEXT.has(goal) ? ONBOARDING_PENDING.stageReadingJd
        : ONBOARDING_PENDING.stageTrack(trackName || "track")
    const second = NEEDS_TARGET_TEXT.has(goal) ? ONBOARDING_PENDING.stageMatching : ONBOARDING_PENDING.stageLayout
    setStage(first)
    if (stageTimer.current) clearTimeout(stageTimer.current)
    stageTimer.current = setTimeout(() => setStage(second), NEEDS_TARGET_TEXT.has(goal) ? 4000 : 1500)
  }

  // ONE build at a time. A double-clicked Done used to send two intents (two LLM reads of
  // the JD). `loading` disables the button, but state updates are async; a ref is not.
  const inFlight = useRef(false)

  const buildRoadmap = async () => {
    if (inFlight.current) return
    inFlight.current = true
    setRoadmapFailed(false)
    setLoading(true)
    startBuildStages()
    try {
      // D7: the journey IS the goal path, so finishing is one intent call. The roadmap is
      // projected from it on demand; there is nothing else to generate.
      await buildJourney()
      // Re-read rather than assume: `ready` is the SERVER's verdict on whether the
      // journey exists, and a 200 from the intent call is not the same claim.
      const fresh = await authService.getProfile()
      setUser(fresh, useAuthStore.getState().authEpoch)
      if (fresh?.onboarding_state?.state !== "ready") setRoadmapFailed(true)
    } catch {
      setRoadmapFailed(true)
    } finally {
      if (stageTimer.current) clearTimeout(stageTimer.current)
      setStage(null)
      setLoading(false)
      inFlight.current = false
    }
  }

  const finishing = useRef(false)
  const finish = async () => {
    if (inFlight.current || finishing.current) return
    finishing.current = true
    setLoading(true)
    setError(null)
    setStage(ONBOARDING_PENDING.stageSaving)
    const epoch = useAuthStore.getState().authEpoch
    try {
      const updated = await authService.updateProfile({
        full_name: fullName || user?.full_name || "Learner",
        // NEVER `experience || "fresher"`. The backend stopped defaulting this column on
        // 2026-08-02 precisely so that "they told us" and "we guessed" stop being the same
        // value — substituting the default here would move the same defect one layer up and
        // hand the server a fabricated answer it can no longer distinguish from a real one.
        // Omitting it leaves the fact unanswered, which is the truth, and the derived
        // onboarding state reports it as missing rather than collected.
        ...(experience ? { experience_level: experience } : {}),
        target_role: trackName ? `${trackName} Developer` : "Software Developer",
        target_companies: skills.join(", "),
        goal,
        learning_track: track,
        focus_areas: focus.join(", "),
        onboarding_completed: true,
      })
      setUser(updated, epoch)
      setIsCompleted(true)
      // Observed, never fire-and-forget: the completion screen decides what it may say
      // from the SERVER's state, and `buildRoadmap` is what moves that state to `ready`.
      await buildRoadmap()
    } catch (err) {
      console.error(err)
      setError("Failed to save your profile. Please try again.")
      setStage(null)
    } finally {
      setLoading(false)
      finishing.current = false
    }
  }

  const next = () => {
    // Skip the track-picker entirely for a role/exam goal — it isn't their destination
    // question, the JD at step 5 is.
    if (step === 1 && !NEEDS_TRACK.has(goal)) return setStep(3)
    // Skip the target-document step entirely for a technology journey rather than showing an
    // empty screen the learner has to click past.
    if (step === 4 && !NEEDS_TARGET_TEXT.has(goal)) return finish()
    return step < lastStep ? setStep(step + 1) : finish()
  }
  // Nobody should be stuck here for want of a document. The same technology journey the
  // first question offers, reached without going back to find it; experience and time are kept.
  const switchToTechnology = async () => {
    if (await persist({ goal: "skill_enhancement" })) {
      setGoal("skill_enhancement")
      setStep(2)
    }
  }
  const prev = () => {
    if (!(step > 1)) return
    // Symmetric with the forward skip above — Back from experience must return to goal,
    // not to a track step this goal never asked.
    if (step === 3 && !NEEDS_TRACK.has(goal)) return setStep(1)
    setStep(step - 1)
  }

  return (
    <div className="flex flex-col min-h-screen bg-[#0f1714] text-[#eaf2ed] font-body-base">
      <BetaBanner />
      {/* Onboarding chrome is deliberately near-empty (owner): no skip link, no profile
          icon, no "Onboarding" label. A relationship is starting — the app stays quiet. */}
      <header className="w-full sticky top-0 bg-[#0f1714]/40 backdrop-blur-xl border-b border-outline-variant/10 h-16 flex items-center px-gutter z-50">
        <div className="text-sm font-semibold text-on-surface-variant/35">Praxis924</div>
      </header>

      <main className="flex-grow flex items-center justify-center p-margin-mobile md:p-stack-lg">
        <div className="max-w-2xl w-full -mt-8 md:-mt-24">
          {!isCompleted && !metLucy ? (
            /* Step 0 — Lucy's welcome (FROZEN layout; see the freeze note below). */
            <div className="glass-card !overflow-visible rounded-2xl before:rounded-2xl p-stack-md md:p-stack-lg shadow-2xl relative animate-fade">
              {/* Decorative glow stays clipped in its own layer; the card itself is
                  overflow-visible so her paws can actually cross the boundary. */}
              <div className="absolute inset-0 overflow-hidden rounded-2xl pointer-events-none">
                <div className="absolute -top-24 -right-24 w-48 h-48 bg-primary/10 blur-[80px] rounded-full" />
              </div>
              <div className="relative z-10 flex flex-col sm:flex-row items-center gap-5 sm:gap-8">
                <LucyExpression expression={expressionFor("greeting")} size={250} priority
                  className="shrink-0 hidden sm:block sm:self-end sm:-mb-[24px] md:-mb-[40px] sm:-ml-3 drop-shadow-[0_12px_14px_rgba(0,0,0,0.42)]" />
                <LucyExpression expression={expressionFor("greeting")} size={160} priority className="shrink-0 sm:hidden" />
                {/* pt-5 drops the heading so its eye line meets Lucy's. FROZEN. */}
                <div className="min-w-0 space-y-3 text-center sm:text-left sm:pt-5 sm:pb-2">
                  <h1 className="font-headline-lg text-3xl font-bold text-on-surface">{LUCY_WELCOME.title}</h1>
                  {LUCY_WELCOME.lines.map((line) => (
                    <p key={line} className="font-body-base text-lg text-on-surface-variant">{line}</p>
                  ))}
                  <div className="flex items-center justify-center sm:justify-start gap-8 pt-3 flex-wrap">
                    {/* bg-primary again: the hoodie was recolored to the brand green
                        (owner ruling), so her palette and the app's are now one. */}
                    <button type="button" onClick={() => {
                      setMetLucy(true)
                      void persist({ onboarding_progress: { welcome_seen: true } })
                    }}
                      className="bg-primary text-[#04261b] px-5 py-2.5 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all flex items-center gap-2">
                      {LUCY_WELCOME.cta} <ArrowRight className="w-4 h-4" />
                    </button>
                    {/* R1 — a REAL exit, not a step forward. "Skip" was borrowing a word
                        that means "skip the whole thing", while only skipping the intro;
                        the owner read it as a way out, because on a deliberately silent
                        screen it was the only thing shaped like one. It now is one.
                        Q2: it records NOTHING. The learner did not decline, they just are
                        not answering now — and a non-event is never made durable. */}
                    <button type="button" onClick={() => router.push("/dashboard")}
                      className="font-body-sm text-on-surface-variant hover:text-on-surface transition-colors">
                      {LUCY_WELCOME.skip}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ) : !isCompleted && !languageConfirmed ? (
            /* Language choice — presentation-only, asked once right after the welcome
               beat. Persisted immediately like every other onboarding answer (§4). */
            <div className="glass-card rounded-2xl p-stack-md md:p-stack-lg shadow-2xl relative animate-fade">
              <div className="space-y-6 text-center">
                <h1 className="font-headline-lg text-2xl font-bold text-on-surface">
                  Choose your learning language
                </h1>
                <p className="font-body-base text-on-surface-variant">
                  You can change this anytime from the header.
                </p>
                <div className="flex items-center justify-center gap-3">
                  {[
                    { value: "en" as const, label: "English" },
                    { value: "hi" as const, label: "हिंदी" },
                  ].map((opt) => (
                    <button key={opt.value} type="button"
                      onClick={async () => {
                        setLanguage(opt.value)
                        await persist({ preferred_language: opt.value,
                                        onboarding_progress: { language_confirmed: true } })
                        setLanguageConfirmed(true)
                      }}
                      className={`px-8 py-4 rounded-xl border text-lg font-semibold transition-all lift ${language === opt.value ? "border-primary bg-primary/10 text-primary" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest text-on-surface"}`}>
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : !isCompleted ? (
            <>
              {/* Soft progress — a label and three dots. Never "Step X of Y", never a
                  percentage: those are a survey's voice, not a conversation's. */}
              <div className="mb-stack-lg flex items-center gap-3">
                <span className="font-code-label text-xs uppercase tracking-wider text-on-surface-variant/70">
                  Getting to know you
                </span>
                <div className="flex gap-1.5" data-testid="onboarding-dots">
                  {/* 7.4: one dot per step THIS learner will see; the current one is wider. */}
                  {mySteps.map((s) => (
                    <span key={s} data-current={s === step ? "" : undefined}
                      className={`h-1.5 rounded-full transition-all ${s === step ? "w-4 bg-primary" : s < step ? "w-1.5 bg-primary" : "w-1.5 bg-surface-container-high"}`} />
                  ))}
                </div>
              </div>

              <div className="glass-card rounded-2xl p-stack-md md:p-stack-lg shadow-2xl relative overflow-hidden">
                <div className="space-y-stack-lg relative z-10 animate-fade" key={step}>
                  {(error || saveError) && (
                    <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-xs text-red-400 text-center">
                      {error || saveError}
                    </div>
                  )}

                  {/* Step 1: Goal — Lucy asks; the card only holds options. */}
                  {step === 1 && (
                    <div className="space-y-6">
                      <LucyAsks
                        state="unprompted_question"
                        line={goal && LUCY_ACK_GOAL[goal] ? LUCY_ACK_GOAL[goal] : LUCY_ONBOARDING.goal.prompt}
                        sub={goal ? undefined : LUCY_ONBOARDING.goal.sub}
                      />
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        {GOALS.map((g) => {
                          const Icon = g.icon
                          const active = goal === g.id
                          return (
                            <button key={g.id} type="button" onClick={() => { setGoal(g.id); void persist({ goal: g.id }) }}
                              className={`text-left p-4 rounded-xl border transition-all lift ${active ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest"}`}>
                              <Icon className={`w-6 h-6 mb-2 ${active ? "text-primary" : "text-on-surface-variant"}`} />
                              <h4 className="font-title-md text-on-surface font-bold">{g.title}</h4>
                              <p className="font-body-sm text-on-surface-variant mt-0.5">{g.desc}</p>
                            </button>
                          )
                        })}
                      </div>
                    </div>
                  )}

                  {/* Step 2: Track — Lucy asks; her line becomes the ack once chosen. */}
                  {step === 2 && (
                    <div className="space-y-6">
                      <LucyAsks
                        state="lesson_intro"
                        line={track ? lucyAckTrack(trackName) : LUCY_ONBOARDING.track.prompt}
                        sub={track ? undefined : LUCY_ONBOARDING.track.sub}
                      />
                      {technologies.length === 0 ? (
                        <p className="text-on-surface-variant text-sm">No technologies available yet. You can still continue and pick later.</p>
                      ) : (
                        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                          {technologies.map((t) => (
                            <button key={t.id} type="button" onClick={() => { setTrack(t.slug); void persist({ learning_track: t.slug }) }}
                              className={`flex flex-col items-start p-4 rounded-xl border transition-all lift ${track === t.slug ? "border-primary bg-primary/10" : "border-outline-variant hover:border-primary/50 bg-surface-container-lowest"}`}>
                              <Sparkles className={`w-5 h-5 mb-2 ${track === t.slug ? "text-primary" : "text-on-surface-variant"}`} />
                              <span className="font-title-md text-on-surface font-semibold">{t.name}</span>
                              {t.description && <span className="font-body-sm text-on-surface-variant mt-0.5 line-clamp-2">{t.description}</span>}
                              {typeof t.published_lesson_count === "number" && (
                                <span className="font-body-sm text-on-surface-variant/80 mt-1" data-testid="track-lesson-count">
                                  {t.published_lesson_count} lessons
                                </span>
                              )}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Step 3: Experience — a plain question. No Lucy here on purpose:
                      one speaker per screen, and she stays meaningful by not being
                      stapled to every one of them. */}
                  {step === 3 && (
                    <div className="space-y-6">
                      <div>
                        <h1 className="font-headline-lg text-2xl font-bold text-on-surface mb-1">
                          {LUCY_ONBOARDING.experience.prompt}
                        </h1>
                        <p className="font-body-base text-on-surface-variant">{LUCY_ONBOARDING.experience.sub}</p>
                      </div>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                        {EXPERIENCE.map((e) => (
                          <button key={e.value} type="button" onClick={() => { setExperience(e.value); void persist({ experience_level: e.value }) }}
                            className={`px-4 py-3 rounded-lg border text-sm transition-all ${experience === e.value ? "bg-primary/20 border-primary text-primary" : "border-outline-variant hover:border-primary/50"}`}>
                            {e.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Step 5: the target document. Only reached by intents that need one —
                      this is where onboarding stops collecting facts and starts computing a
                      journey. */}
                  {step === 5 && (
                    <div className="space-y-4">
                      <div>
                        <h1 className="font-headline-lg text-2xl font-bold text-on-surface mb-1">
                          {goal === "certification"
                            ? "What are you preparing for?"
                            : "What role are you aiming at?"}
                        </h1>
                        <p className="font-body-base text-on-surface-variant">
                          {goal === "certification"
                            ? "Paste the exam objectives or syllabus. Praxis reads it as a target — your lessons still come from the Praxis library."
                            : "Paste the job description. Praxis reads it as a target, not as course material — it decides what you need, then arranges existing lessons around it."}
                        </p>
                      </div>
                      <textarea
                        aria-label={goal === "certification" ? "Exam objectives or syllabus" : "Job description"}
                        aria-describedby="target-text-help"
                        value={targetText}
                        onChange={(e) => setTargetText(e.target.value)}
                        onBlur={() => { void saveDraft(targetText) }}
                        maxLength={DRAFT_MAX}
                        rows={9}
                        placeholder={goal === "certification"
                          ? "Paste the certification syllabus or exam objectives…"
                          : "Paste the full job description…"}
                        className="w-full bg-surface-container-lowest border border-outline-variant rounded-lg px-3 py-2 text-sm text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:border-primary resize-y"
                      />
                      <p id="target-text-help" className="text-xs text-on-surface-variant">
                        {targetText.trim().length < DRAFT_MIN
                          ? `Paste at least ${DRAFT_MIN} characters so Praxis can read the requirements (${targetText.trim().length} so far).`
                          : `${targetText.trim().length} characters`}
                      </p>
                      <div className="text-sm text-on-surface-variant">
                        {goal === "certification" ? "No syllabus yet?" : "No job description yet?"}{" "}
                        <button type="button" onClick={() => { void switchToTechnology() }} disabled={loading || saving}
                          className="font-semibold text-primary hover:underline disabled:opacity-50">
                          Choose a technology to learn instead
                        </button>
                        <span className="block text-xs mt-1">You can add one later from My Goal.</span>
                      </div>
                      {journeyError && <p className="text-sm text-amber-300">{journeyError}</p>}
                    </div>
                  )}

                  {/* Step 4: Weekly commitment — bands, not hours (R5). Plain question,
                      no Lucy: one speaker per screen. */}
                  {step === 4 && (
                    <div className="space-y-6">
                      <div>
                        <h1 className="font-headline-lg text-2xl font-bold text-on-surface mb-1">
                          {LUCY_COMMITMENT.prompt}
                        </h1>
                        <p className="font-body-base text-on-surface-variant">{LUCY_COMMITMENT.sub}</p>
                      </div>
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                        {COMMITMENT.map((c) => (
                          <button key={c.value} type="button"
                            onClick={() => { setCommitment(c.value); void persist({ weekly_commitment: c.value }) }}
                            className={`px-4 py-3 rounded-lg border text-sm transition-all ${commitment === c.value ? "bg-primary/20 border-primary text-primary" : "border-outline-variant hover:border-primary/50"}`}>
                            <span className="font-semibold block">{c.label}</span>
                            <span className="text-xs text-on-surface-variant">{c.sub}</span>
                          </button>
                        ))}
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
                      className="bg-primary text-[#04261b] px-8 py-3 rounded-lg font-bold hover:opacity-90 active:scale-95 transition-all flex items-center gap-2 disabled:opacity-40 disabled:cursor-not-allowed">
                      {loading ? (
                        <><Loader2 className="w-4 h-4 animate-spin" />
                          {/* Name what is actually happening. "Building…" over a JD submission
                              tells the learner nothing about whether Praxis understood them. */}
                          {stage ?? (NEEDS_TARGET_TEXT.has(goal) ? ONBOARDING_PENDING.stageReadingJd : ONBOARDING_PENDING.stageLayout)}
                        </>
                      ) : step === lastStep ? (
                        <>Done <CheckCircle2 className="w-4 h-4" /></>
                      ) : (
                        <>Continue <ArrowRight className="w-4 h-4" /></>
                      )}
                    </button>
                  </div>
                </div>

                <div className="absolute -top-24 -right-24 w-48 h-48 bg-primary/10 blur-[80px] rounded-full pointer-events-none" />
              </div>
            </>
          ) : (
            /* Completion — Lucy's celebration beat: the emotional payoff of onboarding.
               `setup_complete` is the one sanctioned celebration without a capability
               gate (presence map §1, owner ruling). */
            <div className="glass-card rounded-2xl p-stack-lg shadow-2xl text-center py-stack-lg animate-rise">
              {/* R3 — NEVER CELEBRATE UNVERIFIED WORK. Three states, one celebration.
                  Lucy appears only at `ready`: her "now I know where to start" is a claim
                  about a plan that exists, and showing her over a failed build would make
                  her the face of something untrue.

                  `obState === "ready"` ALONE is not enough (found 2026-08-26, browser +
                  network trace, reproduced 1/4 runs under a cold LLM call): `onboarding_state`
                  predates the Goal Engine and derives "ready" from the LEGACY roadmap
                  (`has_roadmap()`) plus the four required facts — and `finish()`'s FIRST
                  `updateProfile()` PATCH can satisfy BOTH on its own, because a track change
                  triggers `_build_and_save_roadmap` synchronously inside that same PATCH. So
                  `obState` can already read "ready" the instant that PATCH returns — BEFORE
                  `buildRoadmap()` (called right after) has even started `buildJourney()`,
                  the call that actually creates the GoalTarget. A learner (or a fast click)
                  landing on "See my path" during that window navigates to `/goal` before the
                  goal exists: `GET /goal-path/current` genuinely 404s at that instant, not a
                  frontend caching bug. `loading` is already true for the ENTIRE `finish()`
                  call — including `buildRoadmap()`/`buildJourney()` — so gating on it here
                  costs nothing new and tracks the REAL operation, not a fixed wait. */}
              {obState === "ready" && !loading ? (
                <>
                  <LucyExpression expression={expressionFor("setup_complete")} size="xl" priority className="mx-auto mb-6" />
                  <h2 className="font-display-lg text-headline-lg text-on-surface mb-2">{LUCY_COMPLETION.title}</h2>
                  <p className="font-body-base text-lg text-on-surface-variant mb-stack-lg max-w-sm mx-auto">
                    {LUCY_COMPLETION.body}
                  </p>
                  {/* Straight to the goal they just described. Dropping a learner on the
                      dashboard here is what made onboarding feel like it had been ignored —
                      they answer "where do you want to go", then land on a page about
                      something else. */}
                  <button type="button" onClick={() => router.push(journeyError ? "/dashboard" : "/goal")}
                    className="bg-primary text-[#04261b] px-10 py-4 rounded-xl font-bold active:scale-95 transition-all">
                    {journeyError ? LUCY_COMPLETION.cta : "See my path"}
                  </button>
                  {journeyError && (
                    <p className="mt-3 text-sm text-amber-300 max-w-sm mx-auto">{journeyError}</p>
                  )}
                </>
              ) : roadmapFailed ? (
                <>
                  <h2 className="font-display-lg text-headline-lg text-on-surface mb-2">
                    {ONBOARDING_PENDING.failedTitle}
                  </h2>
                  <p className="font-body-base text-lg text-on-surface-variant mb-stack-lg max-w-sm mx-auto">
                    {ONBOARDING_PENDING.failedBody}
                  </p>
                  <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
                    <button type="button" onClick={buildRoadmap} disabled={loading}
                      className="bg-primary text-[#04261b] px-8 py-3.5 rounded-xl font-bold active:scale-95 transition-all inline-flex items-center gap-2 disabled:opacity-40">
                      {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RotateCcw className="w-4 h-4" />}
                      {ONBOARDING_PENDING.retry}
                    </button>
                    {/* A failed build must never trap them in onboarding. */}
                    <button type="button" onClick={() => router.push("/dashboard")}
                      className="px-6 py-3.5 text-sm font-semibold text-on-surface-variant hover:text-on-surface transition-colors">
                      {ONBOARDING_PENDING.skip}
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-5" />
                  <h2 className="font-display-lg text-headline-lg text-on-surface mb-2">
                    {ONBOARDING_PENDING.buildingTitle}
                  </h2>
                  {stage && (
                    <p className="font-semibold text-primary mb-2" role="status" aria-live="polite"
                       data-testid="onboarding-stage">
                      {stage}
                    </p>
                  )}
                  <p className="font-body-base text-lg text-on-surface-variant max-w-sm mx-auto">
                    {ONBOARDING_PENDING.buildingBody}
                  </p>
                </>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}

/**
 * Lucy asking a question — ONE speaker per screen. Her face carries the mentor state
 * (presence map §0, never a raw expression), her line is the question, and when the
 * learner answers, the same line becomes her acknowledgment. The card below only
 * ever holds options; it never speaks.
 */
function LucyAsks({ state, line, sub }: { state: "unprompted_question" | "lesson_intro"; line: string; sub?: string }) {
  return (
    <div className="flex items-start gap-4">
      <LucyExpression expression={expressionFor(state)} size={104} className="shrink-0 -mt-1" />
      <div className="min-w-0 pt-1.5">
        <p className="font-headline-lg text-xl sm:text-2xl font-bold text-on-surface leading-snug">{line}</p>
        {sub && <p className="font-body-base text-on-surface-variant mt-1">{sub}</p>}
      </div>
    </div>
  )
}
