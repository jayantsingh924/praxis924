/*
 * Praxis924 — the learner-facing Goal page.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Owns the goal's STATE and the two-step creation flow (paste a JD -> review what Praxis read).
 * The active goal itself is rendered by `goal-overview` in three parts: the one next step,
 * what the role needs, and what Praxis doesn't teach yet. See that file for why the page was
 * reshaped (a new learner could not tell what to do next).
 *
 * It renders exactly what `/goal-path/*` returns. No gap is computed here, nothing is
 * re-sorted: Mentor OS decides, the UI explains (ADR 0020's boundary).
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import { Loader2, Target, ArrowRight, Sparkles, Briefcase, Award, Wrench, MessageSquareText } from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { GuestWall } from "@/domains/identity/components/guest-wall"
import { extractError } from "@/shared/api/errors"
import { goalPathService, GoalPath, GoalAnalysis } from "@/domains/learning/api/goal-path-service"
import { DiagnosticPanel } from "@/domains/learning/components/diagnostic-panel"
import { SkillCheckResults } from "@/domains/learning/components/skill-check-results"
import {
  GoalHeader, NextStepCard, RoleSkills, PlanList, NotOnPraxis,
} from "@/domains/learning/components/goal-overview"

/** The learner's own words for why they are here. Showing the raw enum ("Interview Prep" on a
 *  job-switch goal) reads as Praxis having misunderstood them. */
const INTENT_LABEL: Record<string, string> = {
  job_switch: "Moving into a new role",
  interview_prep: "Preparing for interviews",
  skill_enhancement: "Getting stronger in a technology",
  certification: "Preparing for a certification",
}

export default function GoalPathPage() {
  const token = useAuthStore((s) => s.token)
  // Auth is read synchronously from localStorage, so branching on `token` during the first
  // render hydration-mismatches (React #418). Both sides render the spinner until mounted.
  const [mounted, setMounted] = useState(false)
  useEffect(() => { setMounted(true) }, [])

  const [path, setPath] = useState<GoalPath | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [jd, setJd] = useState("")
  const [submitting, setSubmitting] = useState(false)
  // The creation flow. "idle" = show the current path (or the empty state); "paste" and
  // "review" are the two steps of adding a goal. `review` holds what /analyze detected —
  // nothing is persisted until the learner confirms from that step.
  const [step, setStep] = useState<"idle" | "paste" | "review">("idle")
  const [review, setReview] = useState<GoalAnalysis | null>(null)
  const [targetTitle, setTargetTitle] = useState("")
  const [targetWeeks, setTargetWeeks] = useState(16)
  // The learner CONFIRMS why they are here, on the review step. Defaulting silently to their
  // old onboarding answer is what produced "Preparing for interviews" on a job-switch goal.
  const [intent, setIntent] = useState<string>("")
  // Whether the skill check has a question to ask. `null` until the panel has loaded, so the
  // fallback next-step card never flashes before the check replaces it.
  const [checkPending, setCheckPending] = useState<boolean | null>(null)

  /** `silent` refreshes the path WITHOUT flipping the page to its spinner.
   *
   *  The diagnostic panel calls this after every answer. With the spinner, the whole page
   *  unmounted and the panel came back as a fresh instance — closed, with the "what changed"
   *  explanation gone — so the learner had to press Start again after each question. The data
   *  was correct the entire time; only the remount made it look like nothing happened. */
  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    try {
      setPath(await goalPathService.current())
      setError(null)
    } catch (err: any) {
      // 404 is the ordinary "no goal yet" state, not a failure worth a red banner.
      if (err?.response?.status === 404) { setPath(null); setError(null) }
      else setError(extractError(err, "Failed to load your goal path"))
    } finally {
      setLoading(false)
    }
  }, [])

  // Passed to the diagnostic panel: same read, no spinner, no remount.
  const refreshQuietly = useCallback(() => { load(true) }, [load])

  useEffect(() => { if (mounted && token) load() }, [mounted, token, load])

  const analyze = async () => {
    if (jd.trim().length < 40) return
    setSubmitting(true)
    setError(null)
    try {
      setReview(await goalPathService.analyze(jd.trim()))
      setTargetTitle("")
      setIntent((prev) => prev || path?.goal_type || "job_switch")
      setStep("review")
    } catch (err) {
      setError(extractError(err, "Could not read that job description"))
    } finally {
      setSubmitting(false)
    }
  }

  const confirm = async () => {
    setSubmitting(true)
    setError(null)
    try {
      setPath(await goalPathService.createFromJd(jd.trim(), targetTitle || review?.title, intent, targetWeeks))
      setStep("idle")
      setReview(null)
      setJd("")
    } catch (err) {
      setError(extractError(err, "Could not build a path from that job description"))
    } finally {
      setSubmitting(false)
    }
  }

  if (!mounted || (token && loading)) {
    return <div className="flex justify-center py-24"><Loader2 className="w-7 h-7 text-primary animate-spin" /></div>
  }
  if (!token) {
    return (
      <GuestWall
        icon={<Target className="w-8 h-8 text-primary" />}
        feature="Goal Path"
        description="Paste a job description and Praxis computes the shortest path from your current evidence to that role."
        bullets={[
          "Required skills read from the job description, not invented",
          "Lessons you can already prove are removed from the path",
          "The path recalculates every time you demonstrate a skill",
        ]}
      />
    )
  }

  const learnItems = path?.path.filter((i) => i.action !== "content_gap") ?? []
  const waiting = path?.path.filter((i) => i.action === "content_gap") ?? []
  const waitingIds = new Set(waiting.map((i) => i.skill_id).filter((id): id is string => Boolean(id)))
  // Must-have skills are named first: the card shows three names, so they should be the ones
  // that matter most for the role.
  const mustHave = new Set(path?.gaps.filter((g) => g.priority === "high").map((g) => g.skill_id) ?? [])
  const waitingNames = Array.from(new Set(
    [...waiting]
      .sort((a, b) => Number(mustHave.has(b.skill_id || "")) - Number(mustHave.has(a.skill_id || "")))
      .map((i) => i.skill_name)
      .filter((n): n is string => Boolean(n)),
  ))
  const showOverview = Boolean(path && step === "idle")

  return (
    <div className="space-y-6 max-w-4xl">
      {path && showOverview ? (
        <GoalHeader
          path={path}
          intentLabel={path.goal_type ? INTENT_LABEL[path.goal_type] || path.goal_type.replace(/_/g, " ") : null}
          onRecalculate={() => load()}
          onChangeGoal={() => setStep("paste")}
        />
      ) : (
        <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
          <Target className="w-6 h-6 text-primary" />
          {path ? "Change your goal" : "Your goal"}
        </h1>
      )}

      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400">{error}</div>
      )}

      {/* EMPTY STATE — a learner with no goal must not land on a blank screen that looks
          broken. It also sets expectations before the textarea: Praxis needs a destination,
          and a JD is simply the most precise way to state one. */}
      {!path && step === "idle" && (
        <div className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-6 text-center space-y-4">
          <Target className="w-10 h-10 text-primary mx-auto" />
          <div>
            <h2 className="text-lg font-bold text-on-surface">What are you working toward?</h2>
            <p className="text-sm text-on-surface-variant mt-1 max-w-md mx-auto">
              Tell Praxis your destination. It will compare it against what you have already
              proved and plan only what is genuinely missing.
            </p>
          </div>
          <button
            onClick={() => setStep("paste")}
            className="h-10 px-5 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all"
          >
            <Sparkles className="w-4 h-4" /> Add a goal
          </button>
          <div className="grid sm:grid-cols-2 gap-2 max-w-lg mx-auto pt-2 text-left">
            {[
              { icon: Briefcase, label: "Prepare for a specific job" },
              { icon: MessageSquareText, label: "Prepare for an interview" },
              { icon: Wrench, label: "Learn a technology" },
              { icon: Award, label: "Reach a certification" },
            ].map(({ icon: Icon, label }) => (
              <div key={label} className="flex items-center gap-2 text-[12px] text-on-surface-variant">
                <Icon className="w-3.5 h-3.5 text-primary/70 shrink-0" /> {label}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* STEP 1 — paste */}
      {step === "paste" && (
        <div className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-4 space-y-3">
          <div>
            <h2 className="text-sm font-bold text-on-surface">Paste a job description</h2>
            <p className="text-[11px] text-on-surface-variant mt-0.5">
              Praxis reads it as a target, not as course material. Your lessons still come from the
              Praxis library.
            </p>
          </div>
          {path && (
            <p className="text-[12px] text-amber-300">
              This replaces your current goal — <span className="font-medium">{path.title}</span>.
              That journey will be paused, and your evidence is kept.
            </p>
          )}
          <textarea
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            rows={8}
            placeholder="Paste the full job description here…"
            className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-3 py-2 text-sm text-on-surface placeholder:text-on-surface-variant/50 focus:outline-none focus:ring-2 focus:ring-primary/40 resize-y"
          />
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={analyze}
              disabled={submitting || jd.trim().length < 40}
              className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
            >
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {submitting ? "Reading the role…" : "Analyze"}
            </button>
            <button
              onClick={() => { setStep("idle"); setError(null) }}
              className="h-10 px-3 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
            >
              Cancel
            </button>
            <span className="text-[11px] text-on-surface-variant">
              {jd.trim().length < 40 ? "Paste at least a few lines." : `${jd.trim().length} characters`}
            </span>
          </div>
        </div>
      )}

      {/* STEP 2 — review what was detected, BEFORE anything is stored. The learner confirms
          that Praxis understood the role; a wrong reading is obvious here and costs nothing
          to discard, whereas discovering it under a finished path costs their trust. */}
      {step === "review" && review && (
        <div className="rounded-xl border border-primary/30 bg-primary/[0.04] p-4 space-y-3">
          <div>
            <h2 className="text-sm font-bold text-on-surface">
              Praxis detected {review.mapped_count} skill{review.mapped_count === 1 ? "" : "s"} in this role
            </h2>
            <p className="text-[11px] text-on-surface-variant mt-0.5">
              Nothing is saved yet. Confirm this reading and Praxis will build your path from it.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {review.requirements.map((r) => (
              <span
                key={r.label}
                title={r.mapping_status === "mapped" ? "Praxis teaches this" : "Praxis has no skill for this yet"}
                className={`text-[11px] px-2 py-1 rounded border ${
                  r.mapping_status === "mapped"
                    ? "text-emerald-300 bg-emerald-500/10 border-emerald-500/20"
                    : "text-slate-300 bg-slate-500/10 border-slate-500/20"
                }`}
              >
                {r.mapped_skill_name || r.label}
              </span>
            ))}
          </div>
          {review.related_roles.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[11px] text-on-surface-variant">Related roles you may also mean</p>
              <div className="flex flex-wrap gap-1.5">
                {[review.title, ...review.related_roles].map((role) => {
                  const selected = (targetTitle || review.title) === role
                  return (
                    <button
                      key={role}
                      type="button"
                      onClick={() => setTargetTitle(role === review.title ? "" : role)}
                      className={`text-[11px] px-2.5 py-1 rounded-lg border transition-colors ${
                        selected
                          ? "border-primary text-primary bg-primary/10"
                          : "border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface"
                      }`}
                    >
                      {role}
                    </button>
                  )
                })}
              </div>
              <p className="text-[10px] text-on-surface-variant/80">
                Role suggestions change the path title only; skill requirements remain grounded in the JD you pasted.
              </p>
            </div>
          )}
          {review.unmapped_count > 0 && (
            <p className="text-[11px] text-on-surface-variant">
              {review.unmapped_count} requirement{review.unmapped_count === 1 ? "" : "s"} greyed out —
              Praxis has no lessons for {review.unmapped_count === 1 ? "it" : "them"} yet, and will say so
              rather than invent content.
            </p>
          )}
          <div className="space-y-1.5">
            <p className="text-[11px] text-on-surface-variant">Why are you doing this?</p>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(INTENT_LABEL).map(([value, label]) => (
                <button
                  key={value}
                  onClick={() => setIntent(value)}
                  className={`text-[11px] px-2.5 py-1 rounded-lg border transition-colors ${
                    intent === value
                      ? "border-primary text-primary bg-primary/10"
                      : "border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-1.5">
            <p className="text-[11px] text-on-surface-variant">Target timeline</p>
            <div className="flex flex-wrap gap-1.5">
              {[12, 16, 24].map((weeks) => (
                <button
                  key={weeks}
                  type="button"
                  onClick={() => setTargetWeeks(weeks)}
                  className={`text-[11px] px-2.5 py-1 rounded-lg border transition-colors ${
                    targetWeeks === weeks
                      ? "border-primary text-primary bg-primary/10"
                      : "border-[#3a4a40]/30 text-on-surface-variant hover:text-on-surface"
                  }`}
                >
                  {weeks / 4} months
                </button>
              ))}
            </div>
            <p className="text-[10px] text-on-surface-variant/80">
              Praxis estimates a weekly pace from your time commitment and remaining actions; this is a plan, not a guarantee.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={confirm}
              disabled={submitting}
              className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-all disabled:opacity-50"
            >
              {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <ArrowRight className="w-4 h-4" />}
              {submitting ? "Building your path…" : "Build my path"}
            </button>
            <button
              onClick={() => setStep("paste")}
              className="h-10 px-3 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
            >
              Back
            </button>
          </div>
        </div>
      )}

      {path && showOverview && (
        <>
          <section aria-label="Your next step" className="space-y-2">
            <h2 className="text-[11px] font-semibold uppercase tracking-[0.14em] text-on-surface-variant">Your next step</h2>
            {/* The skill check renders itself when it has something to ask; otherwise the
                next-step card does. Never both: one page, one primary action. */}
            {/* Always mounted: only the check knows whether it has a question left. A skill with
                one answer has left `needs_assessment` but still has questions to ask. */}
            <DiagnosticPanel onAssessed={refreshQuietly} onPending={setCheckPending} showIdleStatus />
            {checkPending === false && (
              <NextStepCard path={path} firstLesson={learnItems.find((i) => i.lesson_id && i.status !== "completed") ?? null} waitingSkills={waitingNames} />
            )}
          </section>

          <SkillCheckResults refreshKey={path} />
          <RoleSkills path={path} waitingIds={waitingIds} />
          <PlanList items={learnItems} skipped={path.skipped} />
          <NotOnPraxis requirements={path.unmapped_requirements} />
        </>
      )}
    </div>
  )
}
