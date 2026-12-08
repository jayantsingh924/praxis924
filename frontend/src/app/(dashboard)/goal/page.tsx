/*
 * Praxis924 — the learner-facing Goal Path (Goal Engine P0, first UI slice).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * This page has ONE job: make it obvious that the path was computed for THIS learner's goal
 * and THIS learner's evidence — not generated as a course. So the two things that lead the
 * page are the removed-lessons line and the gap breakdown, not a lesson list; a lesson list
 * on its own is indistinguishable from any curriculum page and proves nothing.
 *
 * It renders exactly what `/goal-path/*` returns. No gap is computed here, nothing is
 * re-sorted, nothing is filtered: Mentor OS decides, the UI explains (ADR 0020's boundary).
 * Deliberately NOT on /journey — that surface is track-first and 393 lines deep, and folding
 * a goal-first decision surface into it would mean rewriting it. See the plan's open question
 * about which surface ultimately owns this.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import Link from "next/link"
import {
  Loader2, Target, CheckCircle2, ShieldQuestion, GraduationCap, AlertTriangle, ArrowRight,
  Sparkles, RefreshCw, Briefcase, Award, Wrench, MessageSquareText,
} from "lucide-react"
import { useAuthStore } from "@/shared/session/use-auth-store"
import { GuestWall } from "@/domains/identity/components/guest-wall"
import { extractError } from "@/shared/api/errors"
import { goalPathService, GoalPath, GoalPathItem, GoalAnalysis } from "@/domains/learning/api/goal-path-service"
import { DiagnosticPanel } from "@/domains/learning/components/diagnostic-panel"

/** The learner's own words for why they are here. Showing the raw enum ("Interview Prep" on a
 *  job-switch goal) reads as Praxis having misunderstood them. */
const INTENT_LABEL: Record<string, string> = {
  job_switch: "Moving into a new role",
  interview_prep: "Preparing for interviews",
  skill_enhancement: "Getting stronger in a technology",
  certification: "Preparing for a certification",
}

const ACTION_STYLES: Record<string, { label: string; cls: string; icon: typeof GraduationCap }> = {
  learn: { label: "Learn", cls: "text-sky-300 bg-sky-500/10 border-sky-500/20", icon: GraduationCap },
  validate: { label: "Validate", cls: "text-amber-300 bg-amber-500/10 border-amber-500/20", icon: ShieldQuestion },
  content_gap: { label: "Not covered yet", cls: "text-slate-300 bg-slate-500/10 border-slate-500/20", icon: AlertTriangle },
  skip: { label: "Skipped", cls: "text-emerald-300 bg-emerald-500/10 border-emerald-500/20", icon: CheckCircle2 },
}

function StatTile({ value, label, sub, tone }: {
  value: number
  label: string
  sub: string
  tone: "good" | "warn" | "info"
}) {
  const cls = tone === "good" ? "text-emerald-300" : tone === "warn" ? "text-amber-300" : "text-sky-300"
  return (
    <div className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-4">
      <div className={`text-2xl font-bold ${cls}`}>{value}</div>
      <div className="text-sm text-on-surface mt-0.5">{label}</div>
      <div className="text-[11px] text-on-surface-variant mt-0.5">{sub}</div>
    </div>
  )
}

function PathRow({ item, index }: { item: GoalPathItem; index?: number }) {
  const cfg = ACTION_STYLES[item.action] || ACTION_STYLES.learn
  const Icon = cfg.icon
  // Only a real lesson is clickable; a content gap has nothing to open, and linking it
  // somewhere plausible would be worse than saying plainly that Praxis has no lesson yet.
  const body = (
    <div className="flex items-start gap-3 px-3 py-2.5">
      {index != null && (
        <span className="text-xs font-mono text-on-surface-variant/60 w-5 shrink-0 mt-1">{index + 1}</span>
      )}
      <div className={`w-8 h-8 rounded-lg border flex items-center justify-center shrink-0 ${cfg.cls}`}>
        <Icon className="w-4 h-4" />
      </div>
      {/* min-w-0 is what lets the title truncate instead of widening the row. */}
      <div className="flex-1 min-w-0">
        <div className="text-sm text-on-surface font-medium">{item.title}</div>
        <div className="text-[11px] text-on-surface-variant mt-0.5">{item.reason}</div>
      </div>
      <span className={`text-[10px] font-bold px-2 py-0.5 rounded border shrink-0 ${cfg.cls}`}>
        {cfg.label}
      </span>
      {item.week_number && <span className="text-[10px] font-semibold text-on-surface-variant shrink-0">Week {item.week_number}</span>}
      {item.lesson_id && <ArrowRight className="w-4 h-4 text-on-surface-variant/50 shrink-0 mt-1" />}
    </div>
  )
  return item.lesson_id ? (
    <Link href={`/learn/lessons/${item.lesson_id}`} className="block hover:bg-[#1d2a23] transition-colors">
      {body}
    </Link>
  ) : (
    <div>{body}</div>
  )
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
  const [gapDrafts, setGapDrafts] = useState<Record<string, string>>({})
  // The learner CONFIRMS why they are here, on the review step. Defaulting silently to their
  // old onboarding answer is what produced "Preparing for interviews" on a job-switch goal.
  const [intent, setIntent] = useState<string>("")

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

  const requestGapDraft = async (skillId: string | null) => {
    if (!path || !skillId) return
    setGapDrafts((current) => ({ ...current, [skillId]: "starting" }))
    try {
      const result = await goalPathService.generateGapDraft(path.goal_id, skillId)
      setGapDrafts((current) => ({ ...current, [skillId]: result.status }))
    } catch (err) {
      setGapDrafts((current) => ({ ...current, [skillId]: `error:${extractError(err, "Could not request a lesson draft")}` }))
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

  const s = path?.summary
  const unmatchedRequirements = path?.unmapped_requirements.length ?? 0
  const hasNoCatalogMatch = Boolean(path && s && path.requirements.length > 0 && s.required_skills === 0)
  const learnItems = path?.path.filter((i) => i.action !== "content_gap") ?? []
  const gapItems = path?.path.filter((i) => i.action === "content_gap") ?? []

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-on-surface flex items-center gap-2">
            <Target className="w-6 h-6 text-primary" />
            {path ? `Your path to ${path.title}` : "Your path to a goal"}
          </h1>
          <p className="text-on-surface-variant text-sm mt-1">
            Built from your goal and your current evidence — recalculated every time you prove a skill.
          </p>
          {path?.goal_type && (
            <p className="text-[11px] text-on-surface-variant mt-0.5">
              {INTENT_LABEL[path.goal_type] || path.goal_type.replace(/_/g, " ")}
            </p>
          )}
        </div>
        {path && (
          <div className="flex items-center gap-2">
            <button
              // NEVER `onClick={load}`: the MouseEvent lands in `silent` and is truthy, so the
              // explicit Recalculate button would silently stop showing its spinner.
              onClick={() => load()}
              className="h-9 px-3 inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/30 text-sm text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Recalculate
            </button>
            {/* "Change goal", never "New goal": one learner -> one active goal -> one active
                journey. "New" implies a second concurrent journey, which is exactly the model
                Mentor OS cannot keep coherent. */}
            <button
              onClick={() => setStep(step === "idle" ? "paste" : "idle")}
              className="h-9 px-3.5 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors"
            >
              Change goal
            </button>
          </div>
        )}
      </div>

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

      {path && s && step === "idle" && (
        <>
          {unmatchedRequirements > 0 && (
            <section className="rounded-xl border border-amber-400/25 bg-amber-400/[0.06] p-4 space-y-3">
              <div>
                <h2 className="text-sm font-bold text-on-surface">Your goal is saved. Here&apos;s what happens next.</h2>
                <p className="mt-1 text-sm text-on-surface-variant">
                  {hasNoCatalogMatch
                    ? `Praxis found ${path.requirements.length} requirements in this role, but none matched a skill in the current learning catalog. There is no personalized lesson path to start yet.`
                    : `Praxis matched ${s.required_skills} of ${path.requirements.length} role requirements to skills. Start with the available steps below; the unmatched requirements are listed here and are not part of your study path yet.`}
                </p>
                {s.catalog_skills === 0 && (
                  <p className="mt-2 text-xs text-amber-200">
                    The learning catalog isn&apos;t set up in this environment yet. Adding another job description won&apos;t fix this; <Link href="/contact" className="font-semibold underline underline-offset-2">contact Praxis support</Link> so the catalog can be enabled.
                  </p>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                {hasNoCatalogMatch && <Link href="/learn" className="inline-flex h-9 items-center rounded-lg bg-primary-container px-3 text-xs font-bold text-on-primary-container hover:bg-primary">Browse available lessons</Link>}
                <button type="button" onClick={() => setStep("paste")} className="inline-flex h-9 items-center rounded-lg border border-[#3a4a40]/35 px-3 text-xs font-semibold text-on-surface hover:bg-[#1d2a23]">Edit this goal</button>
              </div>
            </section>
          )}
          {path.schedule && (
            <section className="rounded-xl border border-primary/20 bg-primary/[0.04] p-4 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-bold text-on-surface">Your time-boxed plan</h2>
                <span className={`text-xs font-semibold ${path.schedule.state === "at_risk" || path.schedule.state === "blocked_by_content" ? "text-amber-300" : "text-emerald-300"}`}>
                  {path.schedule.state === "complete" ? "Goal plan complete" : path.schedule.state === "blocked_by_content" ? "Waiting for missing lesson content" : path.schedule.state === "at_risk" ? "At risk for target date" : "On track for target date"}
                </span>
              </div>
              <p className="text-xs text-on-surface-variant">
                Target {new Date(path.schedule.target_date).toLocaleDateString()} · about {path.schedule.remaining_actions} actions left · estimated {path.schedule.estimated_weeks_remaining} week{path.schedule.estimated_weeks_remaining === 1 ? "" : "s"} at {path.schedule.weekly_capacity} actions/week.
              </p>
            </section>
          )}
          {/* WHAT PRAXIS UNDERSTOOD — first, because it is the answer to the question a
              learner actually has after submitting a JD: "did it get me?" Everything below is
              only trustworthy if this is right. */}
          <section className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d] p-4 space-y-3">
            <h2 className="text-sm font-bold text-on-surface">What Praxis understood</h2>
            <dl className="grid sm:grid-cols-2 gap-x-6 gap-y-2 text-[12px]">
              <div>
                <dt className="text-on-surface-variant">Your target</dt>
                <dd className="text-on-surface font-medium">{path.title}</dd>
              </div>
              <div>
                <dt className="text-on-surface-variant">Why you&apos;re here</dt>
                <dd className="text-on-surface font-medium">
                  {INTENT_LABEL[path.goal_type || ""] || "Reaching a goal"}
                </dd>
              </div>
            </dl>
            <div>
              <p className="text-[11px] text-on-surface-variant mb-1.5">
                {path.requirements.length} role requirement{path.requirements.length === 1 ? "" : "s"} detected ·{" "}
                {s.required_skills} matched to Praxis skills ·{" "}
                {unmatchedRequirements} need a skill match · {s.content_gaps} need lesson content
              </p>
              <div className="flex flex-wrap gap-1.5">
                {path.gaps.map((g) => (
                  <span key={g.skill_id}
                    className="text-[11px] px-2 py-0.5 rounded border border-emerald-500/25 text-emerald-300 bg-emerald-500/[0.06]">
                    {g.skill_name}
                  </span>
                ))}
                {/* Uncovered requirements are NOT chipped here: the count line above already
                    states how many there are, and the collapsed disclosure below names them.
                    Listing them a third time inline is what turned this section into the data
                    dump it was meant to replace. */}
              </div>
            </div>
            <p className="text-[11px] text-on-surface-variant">
              {path.path.length > 0
                ? "Your next steps are based on this role and what you have already demonstrated."
                : hasNoCatalogMatch
                  ? "No study steps can be recommended until these requirements match the learning catalog."
                  : "Your current evidence already covers the mapped skills in this goal."}
            </p>
          </section>

          {/* THE PROOF LINE. Everything else on this page is a curriculum list; this is the
              only sentence that says the path was shaped by the learner's own evidence. */}
          {s.removed_lessons > 0 && (
            <div className="rounded-xl border border-emerald-500/25 bg-emerald-500/[0.06] p-4 flex items-start gap-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-300 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm text-on-surface font-medium">
                  We removed {s.removed_lessons} lesson{s.removed_lessons > 1 ? "s" : ""} because your
                  evidence already shows you know {s.already_strong === 1 ? "that skill" : "those skills"}.
                </p>
                <p className="text-[11px] text-on-surface-variant mt-0.5">
                  Prove more skills and this path shrinks again.
                </p>
              </div>
            </div>
          )}

          {/* "Needs assessment" is NOT "needs learning". Praxis has no evidence for these
              skills, and saying a learner needs 8 lessons on the strength of zero data is a
              claim it cannot support. The tile states whose gap it is: ours, not theirs. */}
          {/* WHAT PRAXIS DOESN'T KNOW YET + the single next action. This is the PRIMARY call
              to action while anything is unassessed — it renders first and most prominently.
              It no longer hides "Start here" below it (STEP 14 correction, 2026-09-10):
              an all-or-nothing gate on `needs_assessment === 0` made an independently
              teachable, published lesson (a real "learn" item with a real lesson_id)
              invisible for as long as ANY OTHER required skill stayed unassessed — and for a
              skill whose lessons carry no exercise-level `skill_id` tag, that is PERMANENT,
              not a passing state (a genuine content-authoring gap, tracked separately, not
              fixed by this page). Two distinct questions were being conflated: "what does
              Praxis not know about me yet" (the gate's honest job) and "what can I actually
              go learn right now" (a fact the gate has no business hiding). DiagnosticPanel
              stays the PRIMARY suggested action; "Start here" below is AVAILABLE learning —
              not a second competing primary, just no longer a hidden one. */}
          {s.needs_assessment > 0 && <DiagnosticPanel onAssessed={refreshQuietly} />}

          {/* Per-skill honesty. A count alone still lets a learner assume the worst about
              themselves; naming the skills AND saying whose gap it is (ours) does not. */}
          {s.needs_assessment > 0 && (
            <section className="rounded-xl border border-[#3a4a40]/25 bg-[#18221d]/40 p-3 space-y-2">
              <h3 className="text-sm font-bold text-on-surface">
                We haven&apos;t assessed {s.needs_assessment === 1 ? "1 skill" : `${s.needs_assessment} skills`} yet
              </h3>
              <p className="text-[11px] text-on-surface-variant">
                That is a gap in what Praxis knows about you — not a judgement about what you can do.
                The plan below is a starting point until you show us.
              </p>
              <div className="flex flex-wrap gap-1.5">
                {path.gaps.filter((g) => g.status === "needs_assessment").map((g) => (
                  <span
                    key={g.skill_id}
                    className="text-[11px] px-2 py-0.5 rounded border border-[#3a4a40]/30 text-on-surface-variant"
                  >
                    {g.skill_name}
                  </span>
                ))}
              </div>
            </section>
          )}

          {/* Available learning — UNCONDITIONAL now (see the note above DiagnosticPanel).
              Only rendered when there is something real to show: an empty `learnItems` can
              mean either "fully proven" (already said by the removed-lessons line above,
              nothing more to add) or "nothing mapped is teachable yet while other skills are
              still unassessed" — asserting "your evidence already covers everything" would be
              FALSE in the second case, so this section simply says nothing rather than risk
              a dishonest claim. The honest picture in that state already comes from
              DiagnosticPanel + the "haven't assessed" chips + the "not covered yet" details. */}
          {learnItems.length > 0 && (
          <section className="space-y-3">
            <h2 className="text-lg font-bold text-on-surface">
              Start here <span className="text-sm font-normal text-on-surface-variant">· {learnItems.length} actions</span>
            </h2>
            <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden bg-[#18221d]/60">
              {learnItems.map((i, idx) => <PathRow key={i.id} item={i} index={idx} />)}
            </div>
          </section>
          )}

          {path.skipped.length > 0 && (
            <section className="space-y-3">
              <h2 className="text-lg font-bold text-on-surface">
                Skipped <span className="text-sm font-normal text-on-surface-variant">· you already proved these</span>
              </h2>
              <div className="rounded-xl border border-[#3a4a40]/20 divide-y divide-[#3a4a40]/10 overflow-hidden bg-[#18221d]/60">
                {path.skipped.map((i) => <PathRow key={i.id} item={i} />)}
              </div>
            </section>
          )}

          {/* Honesty surfaces: a requirement Praxis cannot teach is stated plainly rather than
              filled with generic content. These are content-roadmap signals, not failures. */}
          {(gapItems.length > 0 || path.unmapped_requirements.length > 0) && (
            <details open={path.unmapped_requirements.length > 0} className="rounded-xl border border-[#3a4a40]/20 bg-[#18221d]/40">
              {/* Keep unmatched requirements visible: these can explain why there is no next step. */}
              <summary className="cursor-pointer select-none px-3 py-2.5 text-sm text-on-surface-variant hover:text-on-surface">
                {gapItems.length + path.unmapped_requirements.length} requirement{gapItems.length + path.unmapped_requirements.length === 1 ? "" : "s"} need coverage
              </summary>
              <div className="px-3 pb-3 space-y-2">
                {gapItems.map((i) => (
                  <div key={i.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#3a4a40]/15 p-2.5">
                    <p className="text-[12px] text-on-surface-variant">
                    <span className="text-on-surface">{i.skill_name}</span> — required by your goal, no
                    published lesson tagged to it yet.
                    </p>
                    <div className="flex items-center gap-2">
                      {gapDrafts[i.skill_id || ""]?.startsWith("error:") && <span role="alert" className="text-[11px] text-red-300">{gapDrafts[i.skill_id || ""].slice(6)}</span>}
                      <button type="button" disabled={!i.skill_id || ["starting", "generating"].includes(gapDrafts[i.skill_id || ""] || "")}
                        onClick={() => requestGapDraft(i.skill_id)}
                        className="inline-flex items-center gap-1.5 rounded-md border border-primary/25 px-2.5 py-1.5 text-[11px] font-semibold text-primary hover:bg-primary/10 disabled:opacity-50">
                        {gapDrafts[i.skill_id || ""] === "generating" || gapDrafts[i.skill_id || ""] === "starting" ? <Loader2 className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
                        {gapDrafts[i.skill_id || ""] === "generating" ? "Draft generating" : gapDrafts[i.skill_id || ""] === "generated" ? "Draft ready for review" : "Request lesson draft"}
                      </button>
                    </div>
                  </div>
                ))}
                {gapItems.length > 0 && <p className="text-[10px] text-on-surface-variant">Requested lessons stay unpublished until reviewed and approved.</p>}
                {path.unmapped_requirements.map((r) => (
                  <p key={r.label} className="text-[12px] text-on-surface-variant">
                    <span className="text-on-surface font-medium">{r.label}</span> — detected in your job description, but not matched to a Praxis skill yet.
                  </p>
                ))}
              </div>
            </details>
          )}

          <p className="text-[11px] text-on-surface-variant">{path.proof}</p>
        </>
      )}
    </div>
  )
}
