/*
 * Praxis924 — Curriculum Planner: propose a structure, review it, then approve.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * The product promise is "AI proposes, you approve". That is enforced by the API —
 * planning and applying are separate endpoints and planning writes nothing — so this
 * component's job is to make the promise *visible* and the review *real*: every
 * proposed domain and path can be dropped before anything is persisted.
 */
"use client"

import { useState } from "react"
import { Lock, Loader2, Sparkles, Trash2, Undo2 } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { type ApplyPlanResult, type CurriculumPlan, type PlannedDomain } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { Modal } from "@/shared/ui/modal"

const EXAMPLE_ROLES = [
  "AI Engineer", "Backend Developer", "Embedded Engineer",
  "Data Scientist", "Full Stack Developer", "DevOps Engineer",
]

type Step = "goal" | "review" | "done"

/** The intent for the common case, offered as one click rather than something to retype. */
const OFFICIAL_INTENT = (tech: string) =>
  `The official ${tech} curriculum — everything a working ${tech} developer should master, ` +
  `from language fundamentals through the major ecosystems.`

export function CurriculumPlannerModal({
  techId,
  technologyName,
  currentDomains,
  initialIntent = "",
  onClose,
  onApplied,
}: {
  techId: string
  technologyName: string
  /** Names of the domains this technology already has, shown BEFORE planning so the
      author can see what will be reused rather than learning it from the result. */
  currentDomains: string[]
  /** Pre-filled intent, e.g. from a Content Gaps link. */
  initialIntent?: string
  onClose: () => void
  onApplied: () => void
}) {
  const [step, setStep] = useState<Step>("goal")
  // The one real input: what should this curriculum achieve?
  const [intent, setIntent] = useState(initialIntent)
  const [showHints, setShowHints] = useState(false)
  const [targetRole, setTargetRole] = useState("")
  const [targetAudience, setTargetAudience] = useState("")
  const [targetDuration, setTargetDuration] = useState("")
  const [runId, setRunId] = useState<string | null>(null)
  const [existingDomains, setExistingDomains] = useState<string[]>(currentDomains)
  const [planning, setPlanning] = useState(false)
  const [applying, setApplying] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [domains, setDomains] = useState<PlannedDomain[]>([])
  const [dropped, setDropped] = useState<Set<string>>(new Set())
  const [result, setResult] = useState<ApplyPlanResult | null>(null)
  const [existingPaths, setExistingPaths] = useState<NonNullable<CurriculumPlan["existing_paths"]>>([])

  const keyOf = (d: number, p?: number | string) => (p === undefined ? `d${d}` : `d${d}p:${p}`)
  const isDropped = (k: string) => dropped.has(k)
  const toggleDropped = (k: string) =>
    setDropped((prev) => {
      const next = new Set(prev)
      if (next.has(k)) next.delete(k)
      else next.add(k)
      return next
    })

  /** What will actually be sent — dropped items are simply absent from the request.
      Existing paths hold lessons, so they can be moved but never dropped. */
  const approved = (): PlannedDomain[] =>
    domains
      .map((d, di) => ({
        ...d,
        paths: d.paths.filter((p, pi) => p.existing_id || (!isDropped(keyOf(di)) && !isDropped(keyOf(di, p.name ?? pi)))),
      }))
      .filter((d) => d.paths.length > 0)

  const totals = () => {
    const a = approved()
    const all = a.flatMap((d) => d.paths.map((p) => ({ p, d })))
    return {
      domains: a.length,
      newDomains: a.filter((d) => !d.existing).length,
      paths: all.filter(({ p }) => !p.existing_id).length,
      moved: all.filter(({ p, d }) => p.existing_id && p.current_domain !== d.name).length,
    }
  }

  /** Move an existing path to another proposed domain (the planner may have guessed wrong). */
  const moveExisting = (fromDi: number, pi: number, toDi: number) =>
    setDomains((prev) => {
      const next = prev.map((d) => ({ ...d, paths: [...d.paths] }))
      const [path] = next[fromDi].paths.splice(pi, 1)
      next[toDi].paths.push({ ...path, review_flag: null })
      return next
    })

  const holdsExisting = (d: PlannedDomain) => d.paths.some((p) => p.existing_id)

  const handlePlan = async () => {
    if (!intent.trim()) {
      setError("Describe what this curriculum should achieve first — that is what the planner works from.")
      return
    }
    setPlanning(true)
    setError(null)
    try {
      const plan = await adminService.planCurriculum(techId, {
        intent: intent.trim(),
        target_role: targetRole.trim() || undefined,
        target_audience: targetAudience.trim() || undefined,
        target_duration: targetDuration.trim() || undefined,
      })
      setDomains(plan.domains ?? [])
      setRunId(plan.run_id)
      setExistingDomains(plan.existing_domains ?? [])
      setExistingPaths(plan.existing_paths ?? [])
      setDropped(new Set())
      setStep("review")
    } catch (err) {
      setError(extractError(err, "Could not plan a curriculum"))
    } finally {
      setPlanning(false)
    }
  }

  const handleApply = async () => {
    const payload = approved()
    if (payload.length === 0) return
    setApplying(true)
    setError(null)
    try {
      setResult(await adminService.applyCurriculumPlan(techId, payload, runId ?? undefined))
      setStep("done")
      onApplied()
    } catch (err) {
      setError(extractError(err, "Could not apply the plan"))
    } finally {
      setApplying(false)
    }
  }

  const t = totals()

  return (
    <Modal
      onClose={onClose}
      maxWidthClass="max-w-3xl"
      icon={<Sparkles className="w-5 h-5 text-primary" />}
      title={step === "done" ? "Plan applied" : `Plan official curriculum — ${technologyName}`}
      footer={
        step === "review" ? (
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <p className="text-xs text-on-surface-variant">
              {t.domains} domain{t.domains === 1 ? "" : "s"} ({t.newDomains} new) ·{" "}
              {t.paths} new learning path{t.paths === 1 ? "" : "s"}
              {t.moved > 0 && <> · {t.moved} existing moved</>}
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setStep("goal")}
                className="px-4 py-2 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
              >
                Back
              </button>
              <button
                onClick={handleApply}
                disabled={applying || (t.paths === 0 && t.moved === 0)}
                className="px-4 py-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary disabled:opacity-40 transition-colors"
              >
                {applying ? "Applying…" : t.paths > 0 ? `Approve & create ${t.paths}` : "Approve"}
              </button>
            </div>
          </div>
        ) : undefined
      }
    >
      {error && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-400 mb-4">
          {error}
        </div>
      )}

      {step === "goal" && planning && (
        <div className="py-10 text-center space-y-3" data-testid="planner-working">
          <Loader2 className="w-7 h-7 animate-spin text-primary mx-auto" />
          <p className="text-sm text-on-surface font-semibold">Planning the curriculum…</p>
          <p className="text-xs text-on-surface-variant">
            Working through {technologyName}&apos;s {existingDomains.length || "existing"} domains and
            proposing learning paths for each. This usually takes 10–30 seconds.
          </p>
          <p className="text-xs text-on-surface-variant opacity-70">
            Nothing is created — you will review the proposal next.
          </p>
        </div>
      )}

      {step === "goal" && !planning && (
        <div className="space-y-4">
          {/* The output contract, stated before anything runs. An author should never
              have to guess how far down the tree a "propose" will reach. */}
          <div className="rounded-xl border border-[#3a4a40]/40 bg-[#18221d] p-3 text-sm">
            <p className="text-on-surface font-semibold mb-1.5">The planner will propose:</p>
            <ul className="space-y-0.5 text-on-surface-variant text-xs">
              <li>✓ Domains — reusing the ones {technologyName} already has</li>
              <li>✓ Learning Paths inside each domain</li>
              <li className="opacity-70">✗ Lessons — not yet, those come later</li>
            </ul>
            <p className="text-primary text-xs mt-2 font-semibold">
              Nothing is created until you review and approve it.
            </p>
          </div>

          {existingDomains.length > 0 && (
            <div className="text-xs text-on-surface-variant">
              <span className="block mb-1.5 text-on-surface-variant/80">
                Existing learning paths keep their lessons — the plan places them, it never recreates them.
              </span>
              <span className="uppercase tracking-wider">Existing domains</span>
              <div className="flex flex-wrap gap-1.5 mt-1.5">
                {existingDomains.map((d) => (
                  <span key={d} className="px-2 py-0.5 rounded bg-[#0f1714] font-mono text-[10px]">{d}</span>
                ))}
              </div>
            </div>
          )}

          {/* The only required input. Not a role: this authors the official catalog,
              and per-learner roadmaps are a separate feature entirely. */}
          <div className="space-y-1.5">
            <label htmlFor="planner-intent" className="text-xs uppercase tracking-wider text-on-surface-variant">
              Describe the curriculum in one sentence
            </label>
            <p className="text-xs text-on-surface-variant">
              Leave role, audience and duration empty to generate the official reference
              curriculum.
            </p>
            <textarea
              id="planner-intent"
              value={intent}
              onChange={(e) => setIntent(e.target.value)}
              rows={3}
              placeholder={OFFICIAL_INTENT(technologyName)}
              className="w-full bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 py-3 text-sm text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
            />
            {!intent.trim() && (
              <button
                onClick={() => setIntent(OFFICIAL_INTENT(technologyName))}
                className="text-xs text-primary hover:underline"
              >
                Use this for the official {technologyName} curriculum
              </button>
            )}
          </div>

          {/* Hints, not gates. Collapsed so they cannot be mistaken for requirements. */}
          <div>
            <button
              onClick={() => setShowHints((v) => !v)}
              className="text-xs text-on-surface-variant hover:text-primary transition-colors"
            >
              {showHints ? "− Hide" : "+ Add"} optional hints (role, audience, duration)
            </button>
            {showHints && (
              <div className="mt-3 space-y-3">
                <p className="text-xs text-on-surface-variant">
                  Optional. Narrows the proposal — leave blank for the full official curriculum.
                </p>
                <div className="space-y-1.5">
                  <label className="text-xs uppercase tracking-wider text-on-surface-variant">Target role</label>
                  <input
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                    placeholder="e.g. Backend Developer"
                    className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
                  />
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {EXAMPLE_ROLES.map((r) => (
                      <button
                        key={r}
                        onClick={() => setTargetRole(targetRole === r ? "" : r)}
                        className={[
                          "text-xs px-2 py-1 rounded-full border transition-colors",
                          targetRole === r
                            ? "border-primary/60 text-primary bg-primary/10"
                            : "border-[#3a4a40]/40 text-on-surface-variant hover:border-primary/50 hover:text-primary",
                        ].join(" ")}
                      >
                        {r}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <label className="text-xs uppercase tracking-wider text-on-surface-variant">Audience</label>
                    <input
                      value={targetAudience}
                      onChange={(e) => setTargetAudience(e.target.value)}
                      placeholder="e.g. career switchers"
                      className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs uppercase tracking-wider text-on-surface-variant">Duration</label>
                    <input
                      value={targetDuration}
                      onChange={(e) => setTargetDuration(e.target.value)}
                      placeholder="e.g. 12 weeks"
                      className="w-full h-11 bg-[#0f1714] border border-[#3a4a40]/30 rounded-lg px-4 text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/40"
                    />
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={onClose}
              className="px-4 py-2 rounded-lg text-sm text-on-surface-variant hover:text-on-surface transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handlePlan}
              // Not disabled on empty input: a dead button with no explanation reads as
              // a broken feature. Clicking with nothing typed now says what is missing.
              disabled={planning}
              data-testid="planner-propose"
              className="px-4 py-2 rounded-lg bg-primary/15 text-primary text-sm font-semibold hover:bg-primary/25 disabled:opacity-40 transition-colors inline-flex items-center gap-2"
            >
              {planning ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {planning ? "Planning…" : "Generate Proposal"}
            </button>
          </div>
        </div>
      )}

      {step === "review" && (
        <div className="space-y-3" data-testid="planner-review">
          <p className="text-sm text-on-surface-variant">
            Review the proposal. Remove anything you do not want —{" "}
            <strong className="text-on-surface">only what remains is created.</strong>
          </p>
          {existingPaths.length > 0 && (
            <p className="text-xs text-on-surface-variant rounded-lg border border-[#3a4a40]/40 bg-[#0f1714] px-3 py-2">
              <Lock className="inline w-3 h-3 mr-1 -mt-0.5" />
              {existingPaths.length} existing path{existingPaths.length === 1 ? "" : "s"} with lessons{" "}
              {existingPaths.length === 1 ? "is" : "are"} marked <span className="text-emerald-300">Existing</span>.
              They can move to another domain but can&apos;t be removed.
            </p>
          )}

          {domains.length === 0 && (
            <p className="text-sm text-on-surface-variant italic py-6 text-center">
              The planner returned no domains. Try a more specific goal.
            </p>
          )}

          {domains.map((d, di) => {
            const domainDropped = isDropped(keyOf(di))
            return (
              <div
                key={`${d.name}-${di}`}
                data-planned-domain={d.name}
                className={[
                  "rounded-xl border p-3",
                  domainDropped
                    ? "border-[#3a4a40]/20 opacity-40"
                    : "border-[#3a4a40]/40 bg-[#18221d]",
                ].join(" ")}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-bold text-on-surface">{d.name}</span>
                      <span className="text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
                        {d.kind}
                      </span>
                      {/* Reused vs new is the single most useful signal here: it tells
                          the author whether approving changes their taxonomy or just
                          fills it in. */}
                      <span
                        className={[
                          "text-[10px] font-mono px-2 py-0.5 rounded",
                          d.existing
                            ? "text-on-surface-variant bg-[#0f1714]"
                            : "text-primary bg-primary/10",
                        ].join(" ")}
                      >
                        {d.existing ? "existing" : "new domain"}
                      </span>
                    </div>
                    {d.rationale && (
                      <p className="text-xs text-on-surface-variant mt-1">{d.rationale}</p>
                    )}
                  </div>
                  <button
                    onClick={() => toggleDropped(keyOf(di))}
                    disabled={holdsExisting(d) && !domainDropped}
                    title={holdsExisting(d) ? "Holds an existing path — move it first" : domainDropped ? "Keep this domain" : "Drop this domain"}
                    aria-label={`${domainDropped ? "Keep" : "Drop"} domain ${d.name}`}
                    className="shrink-0 p-1 text-on-surface-variant hover:text-red-400 disabled:opacity-30 disabled:hover:text-on-surface-variant transition-colors"
                  >
                    {domainDropped ? <Undo2 className="w-4 h-4" /> : <Trash2 className="w-4 h-4" />}
                  </button>
                </div>

                <div className="mt-2 space-y-1">
                  {d.paths.map((p, pi) => {
                    if (p.existing_id) {
                      const moves = p.current_domain && p.current_domain !== d.name
                      return (
                        <div
                          key={`existing-${p.existing_id}`}
                          data-planned-path={p.name ?? ""}
                          data-existing-path=""
                          className="flex items-center gap-2 rounded-lg px-2 py-1.5 border border-emerald-400/20 bg-emerald-400/[0.04]"
                        >
                          <span className="min-w-0 flex-1 text-sm text-on-surface">
                            <span className="truncate">{p.name}</span>
                            <span className="block text-[11px] text-emerald-300/90 mt-0.5">
                              Existing · {p.lesson_count ?? 0} lesson{p.lesson_count === 1 ? "" : "s"}
                              {moves ? ` · moves here from ${p.current_domain}` : " · stays here"}
                            </span>
                            {p.review_flag && (
                              <span className="block text-[11px] text-amber-300 mt-0.5">⚠ {p.review_flag}</span>
                            )}
                          </span>
                          {domains.length > 1 && (
                            <select
                              value={di}
                              onChange={(e) => moveExisting(di, pi, Number(e.target.value))}
                              aria-label={`Domain for ${p.name}`}
                              className="shrink-0 max-w-[10rem] bg-[#0f1714] border border-[#3a4a40]/40 rounded px-1.5 py-1 text-[11px] text-on-surface-variant"
                            >
                              {domains.map((od, odi) => (
                                <option key={`${od.name}-${odi}`} value={odi} disabled={isDropped(keyOf(odi))}>
                                  {od.name}
                                </option>
                              ))}
                            </select>
                          )}
                          <Lock className="w-3.5 h-3.5 shrink-0 text-on-surface-variant" aria-label="Existing path — cannot be removed" />
                        </div>
                      )
                    }
                    const pathDropped = domainDropped || isDropped(keyOf(di, p.name ?? pi))
                    return (
                      <div
                        key={`${p.name}-${pi}`}
                        data-planned-path={p.name ?? ""}
                        className={[
                          "flex items-center gap-2 rounded-lg px-2 py-1.5",
                          pathDropped ? "opacity-40" : "hover:bg-[#1d2a23]",
                        ].join(" ")}
                      >
                        <span className="min-w-0 flex-1 text-sm text-on-surface">
                          <span className="truncate">{p.name}</span>
                          {/* A detector finding is worth nothing if the reviewer cannot
                              see it. Shown inline, not as a tooltip. */}
                          {p.review_flag && (
                            <span className="block text-[11px] text-amber-300 mt-0.5">
                              ⚠ {p.review_flag}
                            </span>
                          )}
                        </span>
                        {p.learning_level && (
                          <span className="shrink-0 hidden sm:inline text-[10px] font-mono text-on-surface-variant bg-[#0f1714] px-2 py-0.5 rounded">
                            {p.learning_level}
                          </span>
                        )}
                        <button
                          onClick={() => toggleDropped(keyOf(di, p.name ?? pi))}
                          disabled={domainDropped}
                          title={isDropped(keyOf(di, p.name ?? pi)) ? "Keep this path" : "Drop this path"}
                          aria-label={`${isDropped(keyOf(di, p.name ?? pi)) ? "Keep" : "Drop"} path ${p.name}`}
                          className="shrink-0 p-1 text-on-surface-variant hover:text-red-400 disabled:opacity-30 transition-colors"
                        >
                          {isDropped(keyOf(di, p.name ?? pi)) ? <Undo2 className="w-4 h-4" /> : <Trash2 className="w-4 h-4" />}
                        </button>
                      </div>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {step === "done" && result && (
        <div className="space-y-3" data-testid="planner-result">
          <p className="text-sm text-on-surface">
            Created <strong>{result.paths_created}</strong> learning path
            {result.paths_created === 1 ? "" : "s"} across{" "}
            <strong>{result.domains_created + result.domains_reused}</strong> domain
            {result.domains_created + result.domains_reused === 1 ? "" : "s"} (
            {result.domains_created} new, {result.domains_reused} reused).
          </p>
          {((result.paths_moved ?? 0) > 0 || (result.domains_removed ?? 0) > 0) && (
            <p className="text-sm text-emerald-300">
              {(result.paths_moved ?? 0) > 0 && (
                <>Moved {result.paths_moved} existing path{result.paths_moved === 1 ? "" : "s"} into place — lessons and learner progress unchanged. </>
              )}
              {(result.domains_removed ?? 0) > 0 && <>Removed the empty default domain.</>}
            </p>
          )}
          {result.skipped.length > 0 && (
            <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-3 text-sm text-amber-300">
              <p className="font-semibold">Skipped:</p>
              <ul className="list-disc list-inside text-xs mt-1 space-y-0.5">
                {result.skipped.map((s) => <li key={s}>{s}</li>)}
              </ul>
            </div>
          )}
          <div className="flex justify-end pt-2">
            <button
              onClick={onClose}
              className="px-4 py-2 rounded-lg bg-primary/15 text-primary text-sm font-semibold hover:bg-primary/25 transition-colors"
            >
              Done
            </button>
          </div>
        </div>
      )}
    </Modal>
  )
}
