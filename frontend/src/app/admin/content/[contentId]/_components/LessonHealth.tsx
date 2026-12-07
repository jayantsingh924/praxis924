/*
 * Praxis924 — admin: Lesson Health banner + findings drawer (replaces the inline
 * Lesson Quality panel). Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * A compact banner (score % + open-suggestion count + Review again) that opens a
 * side drawer of findings/suggestions. Advisory only — NEVER gates publish. Each
 * section-scoped finding offers "Fix with AI": a non-destructive diff (current vs
 * AI-proposed) the author Accepts or Discards; the content is unchanged until Accept.
 */
"use client"

import { useMemo, useState } from "react"
import {
  ShieldCheck, Loader2, AlertTriangle, Lightbulb, CheckCircle2, History,
  ChevronDown, ChevronRight, Wand2, Check, X, RotateCw,
} from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import {
  LessonDetail,
  LessonSection,
  LessonReviewRun,
  ReviewRunStatus,
  SECTION_LABELS,
} from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import { SidePanel } from "@/shared/ui/side-panel"

type Badge = { label: string; cls: string }

function badgeFor(score: number | null | undefined): Badge {
  if (score == null) return { label: "Not reviewed", cls: "text-slate-300 bg-slate-500/15" }
  if (score >= 9) return { label: "Excellent", cls: "text-emerald-300 bg-emerald-500/15" }
  if (score >= 7.5) return { label: "Good", cls: "text-teal-300 bg-teal-500/15" }
  if (score >= 6) return { label: "Acceptable", cls: "text-amber-300 bg-amber-500/15" }
  if (score >= 4) return { label: "Needs Review", cls: "text-orange-300 bg-orange-500/15" }
  return { label: "Major Issues", cls: "text-red-300 bg-red-500/15" }
}

/** Collapses the five-tier badge into a traffic light — the decision an author actually
 * needs before publishing ("is this safe to ship as-is, or do I need to look?"), not a
 * precise score reading. Advisory only, same as the rest of this panel: never gates publish. */
function verdictFor(score: number | null | undefined): { emoji: string; label: string } {
  if (score == null) return { emoji: "⚪", label: "Not reviewed yet" }
  if (score >= 7.5) return { emoji: "🟢", label: "Looks good to publish" }
  if (score >= 6) return { emoji: "🟡", label: "Worth a look before publishing" }
  return { emoji: "🔴", label: "Needs work before publishing" }
}

const STATUS_LABEL: Record<ReviewRunStatus, string> = {
  open: "Open", acknowledged: "Acknowledged", dismissed: "Dismissed",
}

/** Best-effort finding → section targeting (design D7). Findings carry no section
 * id; validator findings name a section label in prose, so match the earliest
 * known section label in the note. Returns null when nothing matches (→ unscoped;
 * no section-scoped fix offered). */
function targetSectionFor(note: string, sections: LessonSection[]): LessonSection | null {
  let best: { idx: number; section: LessonSection } | null = null
  for (const s of sections) {
    const label = SECTION_LABELS[s.section_type] || s.section_type
    const idx = note.indexOf(label)
    if (idx >= 0 && (best === null || idx < best.idx)) best = { idx, section: s }
  }
  return best?.section ?? null
}

function instructionFor(note: string): string {
  return (
    `A quality review flagged this issue with this section: "${note}". ` +
    `Revise the section to resolve it, keeping everything else intact and accurate.`
  )
}

function fmtWhen(iso?: string | null): string {
  if (!iso) return ""
  const d = new Date(iso)
  return isNaN(d.getTime()) ? "" : d.toLocaleString()
}

function ScorePill({ label, value }: { label: string; value: number | null | undefined }) {
  return (
    <div className="rounded-lg bg-[#0f1714] border border-[#3a4a40]/25 px-3 py-2 text-center">
      <div className="text-lg font-bold text-on-surface tabular-nums">{value != null ? value.toFixed(1) : "—"}</div>
      <div className="text-[10px] uppercase tracking-wider text-on-surface-variant mt-0.5">{label}</div>
    </div>
  )
}

type MergedFinding = {
  key: string; severity: string; area: string; note: string
  confidence: number | null; target: LessonSection | null
}

export function LessonHealth({
  lesson,
  reviewRuns,
  busyReview,
  onRunReview,
  onSetStatus,
  onAcceptFix,
}: {
  lesson: LessonDetail
  reviewRuns: LessonReviewRun[]
  busyReview: boolean
  onRunReview: () => void
  onSetStatus: (runId: string, status: ReviewRunStatus) => void
  onAcceptFix: (sectionId: string, proposed: string) => Promise<void>
}) {
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [historyOpen, setHistoryOpen] = useState(false)
  const [dismissed, setDismissed] = useState<Set<string>>(new Set())

  // Fix-with-AI diff state (one active at a time).
  const [fixKey, setFixKey] = useState<string | null>(null)
  const [preview, setPreview] = useState<{ current: string; proposed: string } | null>(null)
  const [previewing, setPreviewing] = useState(false)
  const [accepting, setAccepting] = useState(false)
  const [fixError, setFixError] = useState<string | null>(null)
  const [justFixed, setJustFixed] = useState(false)

  const latest = reviewRuns[0] ?? null
  const prior = reviewRuns.slice(1)
  const badge = badgeFor(latest?.overall_score)
  const verdict = verdictFor(latest?.overall_score)
  const suggestionCount = latest?.ai_review?.suggestions?.length ?? 0
  const healthPct = latest?.overall_score != null ? Math.round(latest.overall_score * 10) : null

  // D6: `allFindings` is the raw list as the review run produced it — unfiltered, used only to
  // recompute `dismissed`-scoped derivations. `findings` (below) is what the UI actually shows.
  const allFindings = useMemo<MergedFinding[]>(() => {
    if (!latest) return []
    const v = (latest.validator_results ?? []).map((f, i) => ({
      key: `v-${i}`, severity: f.severity, area: f.area, note: f.note,
      confidence: null as number | null, target: targetSectionFor(f.note, lesson.sections),
    }))
    const a = (latest.ai_review?.findings ?? []).map((f, i) => ({
      key: `a-${i}`, severity: f.severity, area: f.area, note: f.note,
      confidence: f.confidence, target: targetSectionFor(f.note, lesson.sections),
    }))
    return [...v, ...a]
  }, [latest, lesson.sections])

  // A fixed finding is dismissed the SAME way a suggestion already was (reusing `dismissed`,
  // not a second state shape) — it disappears from both the drawer and the banner's count the
  // moment its fix is accepted, without waiting for a brand-new review run. Optimistic only:
  // the stored `overall_score`/badge below are untouched until an admin explicitly re-reviews.
  const findings = allFindings.filter((f) => !dismissed.has(f.key))
  const suggestions = (latest?.ai_review?.suggestions ?? []).filter((_, i) => !dismissed.has(`s-${i}`))

  const resetFix = () => {
    setFixKey(null); setPreview(null); setPreviewing(false); setAccepting(false); setFixError(null)
  }

  const startFix = async (f: MergedFinding) => {
    if (!f.target) return
    setJustFixed(false); setFixError(null); setPreview(null); setFixKey(f.key); setPreviewing(true)
    try {
      const result = await adminService.previewSectionRevision(f.target.id, instructionFor(f.note))
      setPreview(result)
    } catch (err) {
      setFixError(extractError(err, "Could not generate a revision (the AI provider may be unavailable)."))
    } finally {
      setPreviewing(false)
    }
  }

  const acceptFix = async (f: MergedFinding) => {
    if (!f.target || !preview) return
    setAccepting(true); setFixError(null)
    try {
      await onAcceptFix(f.target.id, preview.proposed)
      // D6: the whole point — this finding must not survive its own accepted fix. Same
      // mechanism a dismissed suggestion already uses, so the drawer AND the banner's count
      // (both filtered through `dismissed`) update in the same render, with no new state shape.
      setDismissed((prev) => new Set(prev).add(f.key))
      resetFix()
      setJustFixed(true)
    } catch (err) {
      setFixError(extractError(err, "Could not apply the revision."))
    } finally {
      setAccepting(false)
    }
  }

  return (
    <section id="quality" className="scroll-mt-24">
      {/* ---- ONE line when there's nothing to see, a little more when there is — never a
           fixed-height card that sits mostly empty (design point 3 + 9). No separate glance
           card elsewhere repeats this; this IS the one place Health lives. ---- */}
      <div className="flex items-start gap-2 flex-wrap py-1">
        <div className="min-w-0">
          <p className="flex items-center gap-1.5 text-sm font-semibold text-on-surface">
            <span className="text-base leading-none" aria-hidden>{verdict.emoji}</span>
            Health · {latest ? `${badge.label}${healthPct != null ? ` · ${healthPct}%` : ""}` : "Not reviewed"}
          </p>
          {latest && (
            <p className="text-[12px] text-on-surface-variant">
              {findings.length} finding{findings.length === 1 ? "" : "s"}
              {suggestionCount > 0 ? ` · ${suggestionCount} suggestion${suggestionCount === 1 ? "" : "s"}` : ""}
              {justFixed && " · fix applied"}
            </p>
          )}
        </div>
        {/* Only ONE prominent button — Review findings when there's something to review,
            Run review when there isn't yet. "Review again" is always available but never
            competes with it: a small text link, not a second equal-weight button. */}
        <div className="ml-auto flex flex-col items-end gap-1">
          {latest ? (
            <button
              onClick={() => setDrawerOpen(true)}
              className="inline-flex items-center gap-1.5 text-xs font-bold h-8 px-3 rounded-lg bg-primary-container text-on-primary-container hover:bg-primary transition-all"
            >
              Review findings{findings.length > 0 ? ` (${findings.length})` : ""}
            </button>
          ) : (
            <button
              onClick={onRunReview}
              disabled={busyReview}
              className="inline-flex items-center gap-1.5 text-xs font-bold h-8 px-3 rounded-lg border border-[#3a4a40]/40 text-on-surface-variant hover:text-primary hover:border-primary/40 transition-all disabled:opacity-60"
              title="Run an independent AI review now"
            >
              {busyReview ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5" />}
              {busyReview ? "Reviewing…" : "Run review"}
            </button>
          )}
          {latest && (
            <button
              onClick={onRunReview}
              disabled={busyReview}
              className="inline-flex items-center gap-1 text-[11px] text-on-surface-variant hover:text-primary transition-colors disabled:opacity-60"
              title="Run an independent AI review now"
            >
              {busyReview ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
              {busyReview ? "Reviewing…" : "Review again"}
            </button>
          )}
        </div>
      </div>

      {/* ---- Findings drawer ---- */}
      <SidePanel
        open={drawerOpen}
        onClose={() => { setDrawerOpen(false); resetFix() }}
        title="Lesson Quality"
        subtitle={latest ? `${badge.label} · ${latest.overall_score?.toFixed(1) ?? "—"}/10` : undefined}
        widthClass="sm:w-[30rem]"
      >
        {latest && (
          <div className="p-4 space-y-4">
            {/* Triage */}
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-on-surface-variant mr-auto">Triage this review</span>
              {(["acknowledged", "dismissed"] as ReviewRunStatus[]).map((s) => (
                <button
                  key={s}
                  onClick={() => onSetStatus(latest.id, latest.status === s ? "open" : s)}
                  className={`text-[11px] font-semibold px-2 h-7 rounded-md border transition-all ${
                    latest.status === s
                      ? "border-primary/50 text-primary bg-primary/10"
                      : "border-[#3a4a40]/40 text-on-surface-variant hover:text-on-surface"
                  }`}
                >
                  {STATUS_LABEL[s]}
                </button>
              ))}
            </div>

            {/* Per-dimension scores */}
            <div className="grid grid-cols-2 gap-2">
              <ScorePill label="Accuracy" value={latest.accuracy_score} />
              <ScorePill label="Pedagogy" value={latest.pedagogy_score} />
              <ScorePill label="Completeness" value={latest.completeness_score} />
              <ScorePill label="Beginner" value={latest.beginner_score} />
            </div>

            {/* Findings */}
            {findings.length > 0 ? (
              <div className="space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant">Findings ({findings.length})</h3>
                {findings.map((f) => {
                  const strong = f.severity === "error" || f.severity === "high"
                  const lowConf = f.confidence != null && f.confidence < 0.5
                  const isFixing = fixKey === f.key
                  return (
                    <div
                      key={f.key}
                      className={`rounded-lg border px-3 py-2 text-xs ${
                        strong ? "border-red-500/25 bg-red-500/5" : "border-[#3a4a40]/25 bg-[#0f1714]"
                      } ${lowConf && !isFixing ? "opacity-70" : ""}`}
                    >
                      <div className="flex items-start gap-2">
                        <AlertTriangle className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${strong ? "text-red-300" : "text-amber-300"}`} />
                        <div className="min-w-0 flex-1">
                          <span className="uppercase tracking-wider text-[10px] text-on-surface-variant mr-1.5">{f.area}</span>
                          <span className="text-on-surface break-words">{f.note}</span>
                          {f.confidence != null && (
                            <span className="text-on-surface-variant/60 ml-1.5">· {Math.round(f.confidence * 100)}%</span>
                          )}
                        </div>
                      </div>

                      {/* Fix with AI — only for section-scoped findings (design D7). */}
                      {f.target && !isFixing && (
                        <button
                          onClick={() => startFix(f)}
                          className="mt-2 inline-flex items-center gap-1.5 text-[11px] font-bold px-2 h-7 rounded-md border border-primary/40 text-primary hover:bg-primary/10 transition-all"
                          title={`Propose an AI revision of ${SECTION_LABELS[f.target.section_type]}`}
                        >
                          <Wand2 className="w-3.5 h-3.5" /> Fix with AI · Revise {SECTION_LABELS[f.target.section_type]}
                        </button>
                      )}

                      {/* Diff preview */}
                      {isFixing && (
                        <div className="mt-2 rounded-lg border border-primary/30 bg-[#0a100d] p-2 space-y-2">
                          {previewing ? (
                            <div className="flex items-center gap-2 py-3 justify-center text-on-surface-variant">
                              <Loader2 className="w-4 h-4 animate-spin text-primary" /> Generating a proposed revision…
                            </div>
                          ) : fixError ? (
                            <div className="text-red-300">{fixError}</div>
                          ) : preview ? (
                            <>
                              <div>
                                <p className="text-[10px] uppercase tracking-wider text-on-surface-variant/70 mb-1">Current</p>
                                <pre className="max-h-32 overflow-auto whitespace-pre-wrap text-[11px] text-on-surface-variant/80 bg-[#0f1714] rounded p-2 border border-[#3a4a40]/20">{preview.current}</pre>
                              </div>
                              <div>
                                <p className="text-[10px] uppercase tracking-wider text-primary/80 mb-1">Proposed</p>
                                <pre className="max-h-40 overflow-auto whitespace-pre-wrap text-[11px] text-on-surface bg-[#101c15] rounded p-2 border border-primary/20">{preview.proposed}</pre>
                              </div>
                            </>
                          ) : null}

                          <div className="flex items-center gap-2">
                            {preview && !fixError && (
                              <button
                                onClick={() => acceptFix(f)}
                                disabled={accepting}
                                className="inline-flex items-center gap-1.5 text-[11px] font-bold px-2.5 h-7 rounded-md bg-primary-container text-on-primary-container hover:bg-primary transition-all disabled:opacity-50"
                              >
                                {accepting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                                {accepting ? "Applying…" : "Accept"}
                              </button>
                            )}
                            <button
                              onClick={resetFix}
                              disabled={accepting}
                              className="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2.5 h-7 rounded-md text-on-surface-variant hover:bg-[#233029] transition-colors disabled:opacity-50"
                            >
                              <X className="w-3.5 h-3.5" /> Discard
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            ) : (
              <p className="text-sm text-emerald-300/90 inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4" /> No issues flagged.
              </p>
            )}

            {/* Suggestions */}
            {suggestions.length > 0 && (
              <div className="space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-on-surface-variant">Suggestions</h3>
                {suggestions.map((s) => {
                  const idx = (latest.ai_review?.suggestions ?? []).indexOf(s)
                  return (
                    <div key={idx} className="flex items-start gap-2 rounded-lg border border-primary/20 bg-primary/5 px-3 py-2 text-xs">
                      <Lightbulb className="w-3.5 h-3.5 mt-0.5 shrink-0 text-primary" />
                      <div className="min-w-0 flex-1">
                        {s.issue && <p className="text-on-surface-variant break-words">{s.issue}</p>}
                        <p className="text-on-surface break-words">{s.recommendation}</p>
                      </div>
                      <button
                        onClick={() => setDismissed((prev) => new Set(prev).add(`s-${idx}`))}
                        className="shrink-0 text-on-surface-variant/60 hover:text-on-surface"
                        title="Dismiss suggestion"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  )
                })}
              </div>
            )}

            {/* D6: an offer, not a gate — the fixed finding already left the list above.
                Re-reviewing gets a genuinely fresh, VERIFIED score; it isn't required to make
                the drawer look done, since it already does. */}
            {justFixed && (
              <button
                onClick={onRunReview}
                disabled={busyReview}
                className="w-full inline-flex items-center justify-center gap-1.5 text-xs font-bold px-3 h-9 rounded-lg border border-primary/40 text-primary hover:bg-primary/10 transition-all disabled:opacity-60"
              >
                {busyReview ? <Loader2 className="w-4 h-4 animate-spin" /> : <RotateCw className="w-4 h-4" />}
                {busyReview ? "Reviewing…" : "Review again for a verified score"}
              </button>
            )}

            <p className="text-[11px] text-on-surface-variant/60">
              {fmtWhen(latest.created_at)}
              {latest.review_provider && latest.review_provider !== "none" && ` · ${latest.review_provider}`}
              {latest.review_model && latest.review_model !== "none" && ` / ${latest.review_model}`}
            </p>

            {/* Prior runs */}
            {prior.length > 0 && (
              <div>
                <button
                  onClick={() => setHistoryOpen((o) => !o)}
                  className="inline-flex items-center gap-1.5 text-xs text-on-surface-variant hover:text-on-surface"
                >
                  {historyOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                  <History className="w-3.5 h-3.5" /> {historyOpen ? "Hide" : "Show"} history ({prior.length})
                </button>
                {historyOpen && (
                  <div className="mt-2 space-y-1.5">
                    {prior.map((run) => {
                      const b = badgeFor(run.overall_score)
                      return (
                        <div key={run.id} className="flex items-center gap-2 flex-wrap rounded-lg bg-[#0f1714] border border-[#3a4a40]/20 px-3 py-2 text-xs">
                          <span className={`inline-flex items-center px-1.5 py-0.5 rounded ${b.cls}`}>{b.label}</span>
                          <span className="text-on-surface-variant">{run.overall_score?.toFixed(1) ?? "—"}/10 · {run.finding_count} finding(s)</span>
                          <span className="text-on-surface-variant/60 ml-auto">{fmtWhen(run.created_at)}</span>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </SidePanel>
    </section>
  )
}
