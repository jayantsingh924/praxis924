"use client"

import Link from "next/link"
import { CheckCircle2, CircleDashed, Clock3, LockKeyhole, ArrowRight, AlertTriangle } from "lucide-react"
import type { GoalPath, GoalPathItem, GoalSkillGap } from "../services/goal-path-service"

function statusCopy(gap: GoalSkillGap) {
  if (gap.status === "already_strong") return "Already proven — Praxis will not reteach this."
  if (gap.status === "needs_validation") return "Some evidence exists — validate this before expanding the path."
  return "This is a learning gap — the lessons below are the preparation for it."
}

function LessonLink({ item }: { item: GoalPathItem }) {
  if (!item.lesson_id) return null
  return (
    <Link
      href={`/learn/lessons/${item.lesson_id}`}
      className="group flex items-center gap-3 rounded-lg border border-outline-variant/25 bg-surface-container-low/50 px-4 py-3 hover:border-primary/40 hover:bg-primary/5 focus-visible:outline focus-visible:outline-1 focus-visible:outline-primary"
      data-goal-roadmap-lesson
    >
      <span className="text-primary/70 text-xs">→</span>
      <span className="min-w-0 flex-1">
        <span className="block text-[14px] font-medium text-on-surface group-hover:text-primary transition-colors">{item.lesson_title ?? item.title}</span>
        <span className="block mt-0.5 text-[11px] text-on-surface-variant/55">Learn in Praxis</span>
      </span>
      <ArrowRight className="w-3.5 h-3.5 shrink-0 text-on-surface-variant/40 group-hover:text-primary transition-colors" />
    </Link>
  )
}

function SkillStep({
  index,
  gap,
  items,
}: {
  index: number
  gap: GoalSkillGap
  items: GoalPathItem[]
}) {
  const proven = gap.status === "already_strong"
  const validation = gap.status === "needs_validation"
  const contentGap = items.some((i) => i.action === "content_gap")

  return (
    <article
      data-goal-roadmap-skill={gap.skill_slug}
      data-status={contentGap ? "content-gap" : gap.status}
      className="relative pl-12 pb-10 last:pb-2"
    >
      <span className="absolute left-0 top-0 flex h-8 w-8 items-center justify-center rounded-full border border-outline-variant/45 bg-surface text-[11px] text-on-surface-variant/60">
        {proven ? <CheckCircle2 className="h-4 w-4 text-primary" aria-hidden /> : validation ? <Clock3 className="h-4 w-4 text-on-surface-variant" aria-hidden /> : <span className="text-primary font-semibold">{index}</span>}
      </span>
      <div className="flex flex-wrap items-baseline gap-3">
        <h3 className="m-0 font-narrative text-[22px] text-on-surface">{gap.skill_name}</h3>
        <span className="text-[10px] uppercase tracking-[0.18em] text-on-surface-variant/45">{gap.priority} priority</span>
      </div>
      <p className="mt-1.5 text-[13px] text-on-surface-variant/70">{statusCopy(gap)}</p>

      {proven && (
        <div className="mt-4 flex items-center gap-2 text-[12px] text-primary/75" data-goal-roadmap-proof>
          <CheckCircle2 className="h-4 w-4" aria-hidden />
          <span>Existing learner evidence is sufficient for this requirement.</span>
        </div>
      )}

      {validation && (
        <div className="mt-4 rounded-lg border border-outline-variant/25 bg-surface-container-low/50 px-4 py-3 text-[12px] text-on-surface-variant/70" data-goal-roadmap-validation>
          <span className="text-on-surface">{items[0]?.title ?? `Validate ${gap.skill_name}`}</span>
          <span className="block mt-1">{items[0]?.reason ?? gap.reason}</span>
        </div>
      )}

      {!proven && !validation && items.length > 0 && (
        <div className="mt-4 space-y-2">
          {items.filter((i) => i.action === "learn").map((item) => <LessonLink key={item.id} item={item} />)}
          {contentGap && (
            <div className="rounded-lg border border-dashed border-primary/35 bg-primary/5 px-4 py-4" data-goal-roadmap-content-gap>
              <div className="flex items-start gap-3">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
                <div>
                  <p className="m-0 text-[14px] font-medium text-on-surface">Content gap — this requirement is not teachable yet</p>
                  <p className="mt-1 text-[12px] leading-relaxed text-on-surface-variant/70">
                    No published Praxis lesson is mapped to {gap.skill_name} yet. This requirement stays on your path; when content is generated and published, it will appear here automatically.
                  </p>
                  <p className="mt-2 text-[11px] text-primary/80">Admin content queue · pending</p>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </article>
  )
}

export function GoalPreparationRoadmap({ goal }: { goal: GoalPath }) {
  const gapsBySkill = new Map(goal.gaps.map((g) => [g.skill_id, g]))
  const itemsBySkill = new Map<string, GoalPathItem[]>()
  for (const item of goal.path) {
    if (!item.skill_id) continue
    const list = itemsBySkill.get(item.skill_id) ?? []
    list.push(item)
    itemsBySkill.set(item.skill_id, list)
  }

  const mapped = goal.gaps
  const unmapped = goal.unmapped_requirements
  const totalRequirements = goal.requirements.length
  const covered = goal.summary.required_skills
  const contentGaps = goal.summary.content_gaps

  return (
    <section data-goal-preparation-roadmap aria-labelledby="goal-roadmap-title" className="mx-auto max-w-[920px]">
      <div className="border-b border-outline-variant/20 pb-8">
        <p className="text-[10px] uppercase tracking-[0.24em] text-primary/80">Interview preparation</p>
        <h1 id="goal-roadmap-title" className="mt-3 font-narrative text-[clamp(30px,5vw,44px)] leading-tight text-on-surface text-balance">
          {goal.title}
        </h1>
        <p className="mt-3 max-w-[70ch] text-[15px] leading-relaxed text-on-surface-variant">
          This is the complete preparation path Praxis built from the job description and your current evidence.
          Existing skills are not blindly re-taught. Available lessons are linked here. Missing curriculum stays visible until it is published.
        </p>

        <div className="mt-6 flex flex-wrap gap-2 text-[12px]">
          <span className="rounded-full border border-outline-variant/30 px-3 py-1.5 text-on-surface-variant">{totalRequirements} JD requirements</span>
          <span className="rounded-full border border-primary/30 bg-primary/5 px-3 py-1.5 text-primary">{covered} mapped skills</span>
          {goal.summary.already_strong > 0 && <span className="rounded-full border border-outline-variant/30 px-3 py-1.5 text-on-surface-variant">{goal.summary.already_strong} already proven</span>}
          {goal.summary.needs_validation > 0 && <span className="rounded-full border border-outline-variant/30 px-3 py-1.5 text-on-surface-variant">{goal.summary.needs_validation} to validate</span>}
          {contentGaps > 0 && <span className="rounded-full border border-primary/30 bg-primary/5 px-3 py-1.5 text-primary">{contentGaps} content gaps</span>}
          {unmapped.length > 0 && <span className="rounded-full border border-outline-variant/30 px-3 py-1.5 text-on-surface-variant">{unmapped.length} not mapped yet</span>}
        </div>
      </div>

      <div className="relative mt-10">
        <div aria-hidden className="absolute left-4 top-3 bottom-6 w-px bg-outline-variant/20" />
        <div className="space-y-0">
          {mapped.map((gap, i) => (
            <SkillStep key={gap.skill_id} index={i + 1} gap={gap} items={itemsBySkill.get(gap.skill_id) ?? []} />
          ))}
        </div>
      </div>

      {unmapped.length > 0 && (
        <div className="mt-10 border-t border-outline-variant/20 pt-8" data-goal-roadmap-unmapped>
          <div className="flex items-center gap-2">
            <LockKeyhole className="h-4 w-4 text-on-surface-variant/50" aria-hidden />
            <h2 className="m-0 font-narrative text-[22px] text-on-surface">Requirements not mapped to a Praxis skill yet</h2>
          </div>
          <p className="mt-2 max-w-[70ch] text-[13px] leading-relaxed text-on-surface-variant/65">
            These came from the JD but do not have a canonical Praxis skill yet. They remain visible instead of disappearing from your preparation plan.
          </p>
          <div className="mt-5 space-y-2">
            {unmapped.map((req) => (
              <div key={req.label} className="rounded-lg border border-outline-variant/20 px-4 py-3" data-goal-roadmap-unmapped-item>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-[14px] text-on-surface/85">{req.label}</span>
                  <span className="text-[10px] uppercase tracking-wider text-on-surface-variant/45">{req.priority}</span>
                </div>
                {req.source_terms.length > 0 && <p className="mt-1 text-[11px] text-on-surface-variant/45">From JD: {req.source_terms.slice(0, 4).join(", ")}</p>}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="mt-10 border-t border-outline-variant/20 pt-6 pb-4">
        <div className="flex items-center gap-3 text-[12px] text-on-surface-variant/60">
          <CircleDashed className="h-4 w-4" aria-hidden />
          <span>As you prove a skill, this path recalculates. As Admin publishes a missing lesson, it becomes a normal lesson here.</span>
        </div>
      </div>
    </section>
  )
}
