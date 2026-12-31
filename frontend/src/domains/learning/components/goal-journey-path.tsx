/*
 * Praxis924 — the Goal Journey: the JD/target's own complete preparation path.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * WHY THIS EXISTS (owner ruling, 2026-08-27): the capped, editorial `/journey` story
 * (`journey-story.tsx`) and the "whole road" explorer both read from
 * `learner_state.journey` / `/roadmap` — a GENERIC curriculum projection. For a learner
 * with an active goal, that is the wrong source: `GET /goal-path/current` already computes
 * the target's COMPLETE requirement set, and the Journey renders THAT exhaustively.
 * "Exhaustive rendering is not wrong on THIS screen" (owner) — nothing the target needs may
 * go missing, so every skill and every not-yet-taught requirement stays visible.
 *
 * PLAIN WORDS (2026-12-09): the first version spoke in engine terms ("content gap", "admin
 * content queue", "canonical skill", "teachable now") and repeated one long sentence under
 * every waiting skill. A new learner could not tell what to do. Each skill now carries a
 * short status, the "lessons are coming" promise is said ONCE, and a goal with no lesson at
 * all opens with the same "your lessons aren't ready yet" card the dashboard shows.
 *
 * ORDERING, without a backend change: `goalPath.gaps` is written in the canonical skill
 * order, so this component walks `gaps` and looks up each skill's outcome from
 * `path`/`skipped` by `skill_slug` rather than inventing an order of its own.
 */
import type { ReactNode } from "react"
import Link from "next/link"
import { ArrowRight, CheckCircle2, Clock, HelpCircle, PlayCircle, CircleDashed } from "lucide-react"
import { GoalPath } from "../api/goal-path-service"
import { LessonsNotReady } from "./lessons-not-ready"
import { NotOnPraxis } from "./goal-overview"
import { lessonStepHref } from "../lib/lesson-steps"

const GOAL_TYPE_LABEL: Record<string, string> = {
  interview_prep: "Preparing for interviews",
  job_switch: "Moving into a new role",
  certification: "Preparing for a certification",
  skill_enhancement: "Getting stronger in a technology",
}

const dot = "absolute -left-[29px] top-1 w-4 h-4 rounded-full flex items-center justify-center"

export function GoalJourneyPath({ goalPath }: { goalPath: GoalPath }) {
  const { summary, gaps, path, skipped, unmapped_requirements: unmapped, title, goal_type } = goalPath

  const learnBySkill = new Map<string, typeof path>()
  const contentGapBySkill = new Map<string, (typeof path)[number]>()
  const practiceBySkill = new Map<string, string>()
  for (const item of path) {
    const slug = item.skill_slug || ""
    if (item.action === "learn") {
      const list = learnBySkill.get(slug) ?? []
      list.push(item)
      learnBySkill.set(slug, list)
    } else if (item.action === "validate" && item.practice_lesson_id) {
      practiceBySkill.set(slug, item.practice_lesson_id)
    } else if (item.action === "content_gap") {
      contentGapBySkill.set(slug, item)
    }
  }

  const waiting = gaps.filter((g) => g.status !== "already_strong" && contentGapBySkill.has(g.skill_slug))
  const ready = gaps.filter((g) => (learnBySkill.get(g.skill_slug)?.length ?? 0) > 0)
  // Nothing to study at all: every skill still to do is waiting for lessons.
  const nothingReady = waiting.length > 0 && path.every((i) => i.action === "content_gap")
  const waitingNames = [...waiting]
    .sort((a, b) => Number(b.priority === "high") - Number(a.priority === "high"))
    .map((g) => g.skill_name)

  const counts = [
    `${summary.required_skills} skill${summary.required_skills === 1 ? "" : "s"} on Praxis`,
    summary.already_strong > 0 && `${summary.already_strong} already proven`,
    ready.length > 0 && `${ready.length} ready to learn`,
    waiting.length > 0 && `${waiting.length} with lessons coming soon`,
  ].filter(Boolean) as string[]

  return (
    <div className="space-y-8" data-testid="goal-journey-path">
      <div>
        <p className="text-[11px] tracking-[0.24em] uppercase text-on-surface-variant/70 mb-2">Your journey</p>
        <h1 className="font-narrative text-[clamp(26px,5vw,34px)] font-normal text-on-surface m-0">{title}</h1>
        <p className="text-sm text-on-surface-variant/80 mt-2 max-w-[60ch]">
          {GOAL_TYPE_LABEL[goal_type || ""] ? `${GOAL_TYPE_LABEL[goal_type || ""]}. ` : ""}
          Every skill this role needs, in the order you&apos;ll learn them.
        </p>
        <p className="mt-3 text-[13px] text-on-surface-variant flex flex-wrap gap-x-2 gap-y-1">
          {counts.map((c, i) => (
            <span key={c}>{i > 0 && <span aria-hidden className="mr-2 text-on-surface-variant/50">·</span>}{c}</span>
          ))}
        </p>
      </div>

      {nothingReady && (
        <LessonsNotReady skills={waitingNames} />
      )}

      {/* The complete path — deliberately NOT capped. */}
      <div className="relative pl-6 border-l border-outline-variant/20 space-y-6">
        {gaps.map((g) => {
          const slug = g.skill_slug
          const optional = g.priority !== "high" && (
            <span className="ml-2 align-middle text-[10px] font-semibold uppercase tracking-wider text-on-surface-variant/60">Nice to have</span>
          )
          if (g.status === "already_strong") {
            return (
              <Row key={slug} slug={slug} icon={<span className={`${dot} bg-progress-done`}><CheckCircle2 className="w-3 h-3 text-on-progress-done" /></span>}
                name={g.skill_name} tag={optional}
                status={<StatusText tone="done">Already proven — you can skip it</StatusText>} />
            )
          }
          if (contentGapBySkill.has(slug)) {
            return (
              <Row key={slug} slug={slug} icon={<span className={`${dot} border border-dashed border-amber-400/60 bg-surface`}><Clock className="w-3 h-3 text-amber-300" /></span>}
                name={g.skill_name} tag={optional} muted
                status={<StatusText tone="waiting">Lessons coming soon</StatusText>} />
            )
          }
          const validating = g.status === "needs_validation"
          const practiceId = practiceBySkill.get(slug)
          const lessons = learnBySkill.get(slug) ?? []
          return (
            <Row key={slug} slug={slug} icon={validating
              ? <span className={`${dot} bg-amber-500/20 border border-amber-400/50`}><HelpCircle className="w-3 h-3 text-amber-400" /></span>
              : <span className={`${dot} bg-primary/15 border border-primary/50`}>
              {lessons.length ? <PlayCircle className="w-3 h-3 text-primary" /> : <CircleDashed className="w-3 h-3 text-primary" />}
            </span>}
              name={g.skill_name} tag={optional}
              status={<StatusText>
                {validating ? (
                  <>Almost there — {practiceId
                    ? <Link href={lessonStepHref(practiceId, "quiz")} className="text-primary hover:underline">a little practice</Link>
                    : "a little practice"} will confirm it</>
                ) : lessons.length
                  ? `${lessons.length} lesson${lessons.length === 1 ? "" : "s"} ready`
                  : g.status === "needs_assessment" ? "Not checked yet" : "Coming up"}
              </StatusText>}>
              {lessons.length > 0 && (
                <ul className="mt-2 space-y-1">
                  {lessons.map((l) => (
                    <li key={l.id}>
                      <Link href={l.lesson_id ? `/learn/lessons/${l.lesson_id}` : "/learn"}
                            className="group inline-flex items-center gap-1.5 text-[14px] text-on-surface-variant hover:text-primary transition-colors">
                        {l.lesson_title || l.title}
                        <ArrowRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Row>
          )
        })}
      </div>

      {/* Said once, not under every waiting skill. */}
      {waiting.length > 0 && !nothingReady && (
        <p className="text-[13px] text-amber-200/80">
          Skills marked &ldquo;Lessons coming soon&rdquo; fill in by themselves once their lessons are
          published — nothing you need to redo.
        </p>
      )}

      <NotOnPraxis requirements={unmapped} defaultOpen />

      <p className="text-[12px] text-on-surface-variant/50">
        Your journey updates by itself as you learn and as new lessons are published.
        {summary.removed_lessons > 0 && ` We skipped ${summary.removed_lessons} lesson${summary.removed_lessons === 1 ? "" : "s"} you already know.`}
      </p>
    </div>
  )
}

function Row({ slug, icon, name, tag, status, muted, children }: {
  slug: string
  icon: ReactNode
  name: string
  tag?: ReactNode
  status: ReactNode
  muted?: boolean
  children?: ReactNode
}) {
  return (
    <div className="relative" data-testid="goal-skill-row" data-skill-slug={slug}>
      {icon}
      <p className={`font-narrative text-[17px] m-0 ${muted ? "text-on-surface/80" : "text-on-surface"}`}>
        <span data-testid="goal-skill-name">{name}</span>{tag}
      </p>
      {status}
      {children}
    </div>
  )
}

function StatusText({ children, tone }: { children: ReactNode; tone?: "done" | "waiting" }) {
  const cls = tone === "done" ? "text-emerald-300/90" : tone === "waiting" ? "text-amber-300/90" : "text-on-surface-variant/75"
  return (
    <p className={`text-[13px] mt-0.5 ${cls}`}>{children}</p>
  )
}
