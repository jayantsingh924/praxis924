/*
 * Praxis924 — the diagnostic panel: find out what the learner already knows (ADR 0032).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Shown on /goal when the path contains skills Praxis has no evidence for. The framing matters
 * as much as the mechanism: this is Praxis admitting what it does not know, not a test the
 * learner can fail. Getting an item wrong simply establishes that the skill is a gap — which is
 * the honest outcome, and exactly what the journey is then built from.
 *
 * There is no stored session: the plan is recomputed server-side on every call, so closing the
 * panel mid-way costs nothing and reopening resumes by itself.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import { CheckCircle2, Loader2, Sparkles, X } from "lucide-react"
import { diagnosticService, DiagnosticPlan } from "../services/goal-path-service"
import { extractError } from "../services/admin-service"
import { mark } from "../services/journey-service"

export function DiagnosticPanel({ onAssessed, onPending }: {
  onAssessed: () => void
  /** Reports whether anything is still waiting to be assessed, so a host surface can decide
   *  what to show INSTEAD (the dashboard hides Today's Mission while this is true). The panel
   *  stays the single owner of that question — no caller re-derives it. */
  onPending?: (pending: boolean) => void
}) {
  const [plan, setPlan] = useState<DiagnosticPlan | null>(null)
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [lastResult, setLastResult] = useState<{
    correct: boolean; skillName: string; state: string; assessed: boolean
  } | null>(null)

  const load = useCallback(async () => {
    try {
      setPlan(await diagnosticService.plan())
    } catch {
      setPlan(null)      // silent: this is an offer, never an error the learner must handle
    }
  }, [])

  useEffect(() => { load() }, [load])
  useEffect(() => {
    onPending?.(Boolean(plan?.has_goal && plan?.next_item))
  }, [plan, onPending])

  const answer = async (choice: string) => {
    if (!plan?.next_item) return
    setBusy(true)
    setError(null)
    try {
      const asked = plan.skills.find((sk) => sk.skill_id === plan.next_item?.skill_id)
      const res = await diagnosticService.answer(plan.next_item.exercise_id, choice)
      setLastResult({
        correct: res.is_correct,
        skillName: asked?.skill_name || "this skill",
        state: (res as any).skill?.state || "",
        assessed: Boolean((res as any).skill?.assessed),
      })
      setPlan(res.plan)
      // The path changes as evidence arrives — the caller owns re-reading it.
      onAssessed()
    } catch (err) {
      setError(extractError(err, "Could not record that answer"))
    } finally {
      setBusy(false)
    }
  }

  // Nothing to assess (no goal, or every required skill already has evidence).
  if (!plan?.has_goal || !plan.next_item) return null

  const item = plan.next_item
  const remaining = plan.remaining_count ?? 0
  // Name them where practical: "2 skills" tells a learner nothing about what is coming.
  const pendingNames = plan.skills
    .filter((sk) => !sk.assessed && sk.items_available > 0)
    .map((sk) => sk.skill_name)
    .slice(0, 3)

  if (!open) {
    return (
      <div className="rounded-xl border border-sky-500/25 bg-sky-500/[0.06] p-4 flex flex-wrap items-center gap-3">
        <Sparkles className="w-5 h-5 text-sky-300 shrink-0" />
        <div className="flex-1 min-w-0">
          <p className="text-sm text-on-surface font-medium">
            {pendingNames.length
              ? `Praxis doesn't have enough evidence for ${pendingNames.join(", ")} yet.`
              : `We haven't assessed ${remaining === 1 ? "1 skill" : `${remaining} skills`} for this goal yet.`}
          </p>
          {/* The sentence this whole feature exists for. Absence of evidence is a fact about
              PRAXIS, not about the learner, and saying so is what separates this from a course
              generator that assumes everyone starts at zero. */}
          <p className="text-[11px] text-on-surface-variant mt-0.5">
            That doesn&apos;t mean you don&apos;t know {remaining === 1 ? "it" : "them"} — it means Praxis has no
            evidence yet. Let&apos;s check, and anything you can already do drops off your path.
          </p>
        </div>
        {/* D4 (dashboard-ia-runtime.spec.ts): "exactly one primary CTA" is measured by
            `[data-journey-primary]`, and `MissionLine` is gated OFF while assessment is
            pending (dashboard/page.tsx) — so THIS is the only actionable control on the page
            for a brand-new goal, and it must carry the same marker or the count reads zero,
            not one. No act name is asserted (`mark(true)` with no `act` arg): "assess a
            skill" is not yet in the Authority's closed act vocabulary (D3), and inventing one
            for this alone is a bigger contract change than this fix warrants. */}
        <button
          onClick={() => setOpen(true)}
          className="h-9 px-3.5 rounded-lg bg-sky-500/20 text-sky-100 text-sm font-bold hover:bg-sky-500/30 transition-colors shrink-0"
          {...mark(true)}
        >
          Start
        </button>
      </div>
    )
  }

  return (
    <div className="rounded-xl border border-sky-500/25 bg-[#18221d] p-4 space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold text-on-surface">What do you already know?</h2>
          <p className="text-[11px] text-on-surface-variant mt-0.5">
            {/* Said plainly, because a learner who thinks this is a test will guess. */}
            Not a test — this is Praxis working out where to start. Skip anything you have not seen.
          </p>
        </div>
        <button
          onClick={() => setOpen(false)}
          className="text-on-surface-variant hover:text-on-surface transition-colors shrink-0"
          aria-label="Close"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {error && <p className="text-sm text-red-400">{error}</p>}

      {/* WHAT CHANGED, and WHY. A status that moves without an explanation reads as the
          product deciding things about the learner behind their back. */}
      {lastResult && (
        <div className={`rounded-lg border p-2.5 ${
          lastResult.correct
            ? "border-emerald-500/25 bg-emerald-500/[0.06]"
            : "border-[#3a4a40]/30 bg-[#0f1714]"
        }`}>
          <p className="text-[12px] text-on-surface">
            {lastResult.correct
              ? `Nice — that counts as evidence for ${lastResult.skillName}.`
              : `Noted. Praxis now has evidence that ${lastResult.skillName} is worth spending time on.`}
          </p>
          {lastResult.assessed && (
            <p className="text-[11px] text-on-surface-variant mt-1">
              {lastResult.skillName} is no longer unassessed — your path has been recalculated
              from what you just showed.
            </p>
          )}
        </div>
      )}

      <p className="text-sm text-on-surface whitespace-pre-wrap">{item.question}</p>

      <div className="grid gap-2">
        {item.options.length > 0 ? (
          item.options.map((opt) => (
            <button
              key={opt}
              onClick={() => answer(opt)}
              disabled={busy}
              className="text-left px-3 py-2 rounded-lg border border-[#3a4a40]/30 text-sm text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-50"
            >
              {opt}
            </button>
          ))
        ) : (
          <p className="text-[12px] text-on-surface-variant">
            This question has no options recorded — skipping it.
          </p>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3 pt-1">
        {busy && <Loader2 className="w-4 h-4 animate-spin text-primary" />}
        <span className="text-[11px] text-on-surface-variant">
          {plan.assessed_count ? (
            <span className="text-emerald-300 inline-flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" /> {plan.assessed_count} assessed
            </span>
          ) : null}
          {plan.assessed_count && remaining ? " · " : ""}
          {remaining ? `${remaining} still to go` : "All set"}
        </span>
      </div>
    </div>
  )
}
