/*
 * Praxis924 — the Goal Journey: the JD/target's own complete preparation path.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS EXISTS (owner ruling, 2026-08-27): the capped, editorial `/journey` story
 * (`journey-story.tsx`) and the "whole road" explorer both read from
 * `learner_state.journey` / `/roadmap` — a GENERIC curriculum projection. For a learner
 * with an active goal, that is the wrong source: the backend's `GET /goal-path/current`
 * already computes the JD/target's COMPLETE requirement set (proven / teachable / content
 * gap / unmapped), and the Journey must render THAT contract exhaustively, not a
 * re-derived, capped slice of something else. Measured: a Deloitte-shaped JD produced a
 * clean-looking but silently narrowed journey — `.NET`/`Agentic AI`/`C#` with no visible
 * trace that most of the JD's competencies had no canonical skill yet.
 *
 * "Exhaustive rendering is not wrong on THIS screen" (owner) — the capped past/future
 * philosophy in `journey-story.tsx` stays exactly as-is for a learner with no goal; this
 * component is a deliberate, separate exception for the one surface where the whole
 * target must be visible, scrollable, start to end.
 *
 * ORDERING, without a backend change: `goalPath.gaps` is written by
 * `goal_path_service.build_path()` inside ONE loop over the canonical skill order, one
 * entry per required (mapped) skill, before that skill is branched into skip/validate/
 * content_gap/learn — so its order IS the canonical order. This component walks `gaps`
 * and looks up each skill's actual outcome from `path`/`skipped` by `skill_slug`, rather
 * than re-deriving an order of its own (a second ordering is exactly how two surfaces
 * drift apart).
 */
import Link from "next/link"
import { CheckCircle2, Clock, HelpCircle, PlayCircle } from "lucide-react"
import { GoalPath } from "../services/goal-path-service"

const GOAL_TYPE_LABEL: Record<string, string> = {
  interview_prep: "Your interview preparation",
  job_switch: "Your job-switch preparation",
  certification: "Your certification preparation",
  skill_enhancement: "Your learning path",
}

export function GoalJourneyPath({ goalPath }: { goalPath: GoalPath }) {
  const { summary, gaps, path, skipped, unmapped_requirements: unmapped, title, goal_type } = goalPath

  const learnBySkill = new Map<string, typeof path>()
  const contentGapBySkill = new Map<string, (typeof path)[number]>()
  const validateBySkill = new Map<string, (typeof path)[number]>()
  for (const item of path) {
    const slug = item.skill_slug || ""
    if (item.action === "learn") {
      const list = learnBySkill.get(slug) ?? []
      list.push(item)
      learnBySkill.set(slug, list)
    } else if (item.action === "content_gap") {
      contentGapBySkill.set(slug, item)
    } else if (item.action === "validate") {
      validateBySkill.set(slug, item)
    }
  }
  const skippedBySkill = new Map(skipped.map((s) => [s.skill_slug || "", s]))

  return (
    <div className="space-y-8" data-testid="goal-journey-path">
      {/* Header — what this journey IS, in the learner's own words, not a data dump. */}
      <div>
        <p className="text-[11px] tracking-[0.24em] uppercase text-on-surface-variant/70 mb-2">
          {GOAL_TYPE_LABEL[goal_type || ""] || "Your preparation path"}
        </p>
        <h1 className="font-narrative text-[clamp(26px,5vw,34px)] font-normal text-on-surface m-0">{title}</h1>
        <p className="text-sm text-on-surface-variant/80 mt-2 max-w-[60ch]">
          Praxis analysed this target against your existing evidence and curriculum — this is
          the complete requirement set, not just what already has lessons.
        </p>
        <div className="flex flex-wrap gap-x-6 gap-y-1.5 mt-4 text-[13px] text-on-surface-variant">
          <span>{summary.required_skills} requirements</span>
          <span className="text-on-surface-variant/50">·</span>
          <span>{summary.already_strong} already proven</span>
          <span className="text-on-surface-variant/50">·</span>
          <span>{summary.covered_skills} teachable now</span>
          <span className="text-on-surface-variant/50">·</span>
          <span>{summary.content_gaps} content gap{summary.content_gaps === 1 ? "" : "s"}</span>
          {unmapped.length > 0 && (
            <>
              <span className="text-on-surface-variant/50">·</span>
              <span>{unmapped.length} not mapped yet</span>
            </>
          )}
        </div>
      </div>

      {/* The complete path — deliberately NOT capped. This screen's whole point is that
          nothing required by the target is allowed to go missing. */}
      <div className="relative pl-6 border-l border-outline-variant/20 space-y-7">
        {gaps.map((g) => {
          const slug = g.skill_slug
          if (g.status === "already_strong") {
            const skip = skippedBySkill.get(slug)
            return (
              <div key={slug} className="relative">
                <span className="absolute -left-[29px] top-0.5 w-4 h-4 rounded-full bg-progress-done flex items-center justify-center">
                  <CheckCircle2 className="w-3 h-3 text-on-progress-done" />
                </span>
                <p className="font-narrative text-[17px] text-on-surface m-0">{g.skill_name}</p>
                <p className="text-[13px] text-on-surface-variant/70 mt-0.5">
                  Already proven — {skip?.reason || "existing evidence already supports this, no re-teaching needed."}
                </p>
              </div>
            )
          }
          if (g.status === "needs_validation") {
            const item = validateBySkill.get(slug)
            return (
              <div key={slug} className="relative">
                <span className="absolute -left-[29px] top-0.5 w-4 h-4 rounded-full bg-amber-500/20 border border-amber-400/50 flex items-center justify-center">
                  <HelpCircle className="w-3 h-3 text-amber-400" />
                </span>
                <p className="font-narrative text-[17px] text-on-surface m-0">{g.skill_name}</p>
                <p className="text-[13px] text-on-surface-variant/70 mt-0.5">
                  {item?.reason || "Some evidence exists — validate before learning more."}
                </p>
              </div>
            )
          }
          const gapItem = contentGapBySkill.get(slug)
          if (gapItem) {
            return (
              <div key={slug} className="relative">
                <span className="absolute -left-[29px] top-0.5 w-4 h-4 rounded-full border border-dashed border-on-surface-variant/40 bg-surface flex items-center justify-center">
                  <Clock className="w-3 h-3 text-on-surface-variant/60" />
                </span>
                <p className="font-narrative text-[17px] text-on-surface/85 m-0">{g.skill_name}</p>
                <p className="text-[13px] text-on-surface-variant/60 italic mt-0.5">
                  Content gap — Praxis needs a lesson for this. It has been added to the admin
                  content queue; once published, it will appear here automatically — no need to
                  redo onboarding.
                </p>
              </div>
            )
          }
          const lessons = learnBySkill.get(slug) ?? []
          return (
            <div key={slug} className="relative">
              <span className="absolute -left-[29px] top-0.5 w-4 h-4 rounded-full bg-primary/15 border border-primary/50 flex items-center justify-center">
                <PlayCircle className="w-3 h-3 text-primary" />
              </span>
              <p className="font-narrative text-[17px] text-on-surface m-0">{g.skill_name}</p>
              {lessons.length > 0 ? (
                <>
                  <p className="text-[12px] text-on-surface-variant/60 mt-0.5">
                    {lessons.length} lesson{lessons.length === 1 ? "" : "s"} available
                  </p>
                  <ul className="mt-1.5 space-y-1">
                    {lessons.map((l) => (
                      <li key={l.id}>
                        <Link href={l.lesson_id ? `/learn/lessons/${l.lesson_id}` : "/learn"}
                              className="text-[14px] text-on-surface-variant hover:text-primary transition-colors">
                          {l.lesson_title || l.title}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </>
              ) : (
                <p className="text-[13px] text-on-surface-variant/70 mt-0.5">{g.reason}</p>
              )}
            </div>
          )
        })}

        {/* Unmapped — no canonical skill exists yet. Visible, never silently dropped. */}
        {unmapped.length > 0 && (
          <div className="relative">
            <span className="absolute -left-[29px] top-0.5 w-4 h-4 rounded-full border border-dashed border-on-surface-variant/25 bg-surface" />
            <p className="font-narrative text-[15px] text-on-surface-variant/70 m-0">
              {unmapped.length} requirement{unmapped.length === 1 ? "" : "s"} Praxis doesn't have a canonical skill for yet
            </p>
            <ul className="mt-1.5 flex flex-wrap gap-1.5">
              {unmapped.map((r) => (
                <li key={r.label} className="text-[12px] px-2 py-0.5 rounded-full border border-outline-variant/40 text-on-surface-variant/70">
                  {r.label}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <p className="text-[12px] text-on-surface-variant/45 pt-2">
        End of your current preparation path. Proving a skill removes unneeded teaching from
        it; newly published lessons enter it automatically — this page always reflects the
        latest state, no rebuild needed.
      </p>
    </div>
  )
}
