/*
 * Praxis924 — the learner's view of an active goal (/goal).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Three questions, in this order, and nothing else above the fold:
 *   1. What should I do now?     -> ONE next-step card (skill check, a lesson, or an honest
 *                                    "lessons are being prepared").
 *   2. What does this role need? -> each skill ONCE, must-have first, with a plain status.
 *   3. What else did the JD say? -> collapsed: things Praxis doesn't teach yet.
 *
 * The previous page said the same four skills three times, used engine words ("evidence",
 * "coverage", "tagged", "matched to Praxis skills"), led with "Change goal" as the only
 * primary button, and asked the learner to "Request lesson draft" — an admin action. A new
 * learner landed on it and could not tell what to do next.
 *
 * Still render-only: every status, priority and ordering comes from `/goal-path/current`.
 * The one thing decided here is presentation: grouping must-have vs nice-to-have, and
 * splitting soft skills out of the "not on Praxis yet" list.
 */
"use client"

import { useEffect, useRef, useState, type ReactNode } from "react"
import Link from "next/link"
import {
  ArrowRight, BookOpen, CheckCircle2, ChevronDown, Clock, MessageSquareText, MoreHorizontal,
  RefreshCw, Target, Pencil, Sparkles, CircleDashed, GraduationCap, ShieldCheck, Hourglass,
} from "lucide-react"
import type { GoalPath, GoalPathItem, GoalSkillGap, GoalRequirement } from "../api/goal-path-service"
import { lessonStepHref } from "../lib/lesson-steps"

const card = "rounded-2xl border border-outline-variant/25 bg-surface-container-low"

const sameText = (a: string, b: string) => a.trim().toLowerCase() === b.trim().toLowerCase()

/* ----------------------------------------------------------------------------- header */

export function GoalHeader({ path, intentLabel, onRecalculate, onChangeGoal }: {
  path: GoalPath
  intentLabel: string | null
  onRecalculate: () => void
  onChangeGoal: () => void
}) {
  const sch = path.schedule
  // "Waiting for content" is explained by the next-step card; repeating it here as a red-ish
  // status made the first line of the page read as a failure.
  const pace = sch && (sch.state === "on_track" || sch.state === "at_risk" || sch.state === "complete")
    ? { on_track: "On track", at_risk: "Behind schedule", complete: "Plan complete" }[sch.state]
    : null
  return (
    <header className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-primary/80 flex items-center gap-1.5">
          <Target className="w-3.5 h-3.5" /> Your goal
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold text-on-surface leading-tight">{path.title}</h1>
        <p className="mt-1.5 text-sm text-on-surface-variant flex flex-wrap items-center gap-x-2 gap-y-1">
          {intentLabel && <span>{intentLabel}</span>}
          {sch && (
            <>
              {intentLabel && <span aria-hidden className="text-outline">·</span>}
              <span>Target {new Date(sch.target_date).toLocaleDateString(undefined, { month: "short", year: "numeric" })}</span>
            </>
          )}
          {pace && (
            <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${
              sch?.state === "at_risk" ? "bg-amber-400/10 text-amber-300" : "bg-emerald-400/10 text-emerald-300"
            }`}>{pace}</span>
          )}
        </p>
      </div>
      <GoalMenu onRecalculate={onRecalculate} onChangeGoal={onChangeGoal} />
    </header>
  )
}

function GoalMenu({ onRecalculate, onChangeGoal }: { onRecalculate: () => void; onChangeGoal: () => void }) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const close = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false) }
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false) }
    document.addEventListener("mousedown", close)
    document.addEventListener("keydown", esc)
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc) }
  }, [open])
  const item = "w-full flex items-center gap-2.5 px-3 py-2 text-sm text-on-surface hover:bg-surface-container-high text-left"
  return (
    <div ref={ref} className="relative shrink-0">
      <button
        type="button"
        aria-label="Goal options"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="h-9 w-9 inline-flex items-center justify-center rounded-lg border border-outline-variant/30 text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors"
      >
        <MoreHorizontal className="w-4 h-4" />
      </button>
      {open && (
        <div role="menu" className="absolute right-0 mt-2 w-48 z-20 overflow-hidden rounded-xl border border-outline-variant/30 bg-surface-container shadow-xl">
          {/* NEVER `onClick={onRecalculate}` directly: the MouseEvent would land in load's
              `silent` argument and the refresh would stop showing its spinner. */}
          <button role="menuitem" className={item} onClick={() => { setOpen(false); onRecalculate() }}>
            <RefreshCw className="w-4 h-4 text-on-surface-variant" /> Refresh plan
          </button>
          {/* "Change", never "New": one learner -> one active goal -> one journey. */}
          <button role="menuitem" className={item} onClick={() => { setOpen(false); onChangeGoal() }}>
            <Pencil className="w-4 h-4 text-on-surface-variant" /> Change goal
          </button>
        </div>
      )}
    </div>
  )
}

/* -------------------------------------------------------------------------- next step */

/** Shown when there is NO skill check to take. The check itself (DiagnosticPanel) is
 *  rendered by the page in this slot when it has something to ask. */
export function NextStepCard({ path, firstLesson, waitingSkills }: {
  path: GoalPath
  firstLesson: GoalPathItem | null
  waitingSkills: string[]
}) {
  const s = path.summary

  if (s.catalog_skills === 0) {
    return (
      <NextStep
        icon={<Hourglass className="w-5 h-5" />}
        tone="warning"
        title="Lessons aren't set up here yet"
        body="This Praxis environment has no learning catalog yet, so there's nothing to plan from. Changing your goal won't fix this."
        primary={{ href: "/contact", label: "Contact support" }}
      />
    )
  }

  if (firstLesson?.lesson_id) {
    const lessonTitle = firstLesson.lesson_title || firstLesson.title
    return (
      <NextStep
        icon={<GraduationCap className="w-5 h-5" />}
        // A lesson named after its skill would read "AGENTIC AI / Agentic AI".
        eyebrow={firstLesson.skill_name && !sameText(firstLesson.skill_name, lessonTitle) ? firstLesson.skill_name : undefined}
        title={lessonTitle}
        body={firstLesson.action === "validate"
          ? "You've started on this. A short lesson and practice will confirm it."
          : "This is the first lesson on your plan."}
        primary={{ href: `/learn/lessons/${firstLesson.lesson_id}`, label: "Start lesson" }}
      />
    )
  }

  if (waitingSkills.length > 0 || (path.requirements.length > 0 && s.required_skills === 0)) {
    const names = waitingSkills.slice(0, 3).join(", ") + (waitingSkills.length > 3 ? ` and ${waitingSkills.length - 3} more` : "")
    return (
      <NextStep
        icon={<Hourglass className="w-5 h-5" />}
        tone="warning"
        eyebrow="Waiting for lessons"
        title="Your lessons aren't ready yet"
        body={waitingSkills.length
          ? `Praxis doesn't have lessons for ${names} yet. We've let the team know you need them, and they'll show up here once they're published.`
          : "None of the skills in this role are on Praxis yet. We've let the team know, and lessons will show up here once they're published."}
        hint="Meanwhile, Lucy can talk you through what this role expects."
        primary={{ href: "/chat", label: "Ask Lucy about this role", icon: <MessageSquareText className="w-4 h-4" /> }}
        secondary={{ href: "/learn", label: "Browse all lessons" }}
      />
    )
  }

  return (
    <NextStep
      icon={<CheckCircle2 className="w-5 h-5" />}
      title="You've covered what Praxis can check for this role"
      body="Every skill Praxis teaches for this goal is already shown. Keep it sharp with practice, or explore more lessons."
      primary={{ href: "/learn", label: "Browse lessons" }}
    />
  )
}

/** `warning` = the learner is blocked (amber), never the green "go" frame. */
function NextStep({ icon, eyebrow, title, body, hint, primary, secondary, tone = "go" }: {
  tone?: "go" | "warning"
  icon: ReactNode
  eyebrow?: string
  title: string
  body: string
  hint?: string
  primary: { href: string; label: string; icon?: ReactNode }
  secondary?: { href: string; label: string }
}) {
  return (
    <div role={tone === "warning" ? "status" : undefined} className={`rounded-2xl border p-5 sm:p-6 ${
      tone === "warning"
        ? "border-amber-400/40 bg-amber-400/[0.07]"
        : "border-primary/30 bg-gradient-to-br from-primary/[0.09] to-transparent"
    }`}>
      <div className="flex items-start gap-4">
        <div className={`hidden sm:flex w-11 h-11 rounded-xl items-center justify-center shrink-0 ${
          tone === "warning" ? "bg-amber-400/15 text-amber-300" : "bg-primary/15 text-primary"
        }`}>
          {icon}
        </div>
        <div className="min-w-0 flex-1">
          {eyebrow && <p className={`text-[11px] font-semibold uppercase tracking-wider ${tone === "warning" ? "text-amber-300" : "text-primary/80"}`}>{eyebrow}</p>}
          <h3 className="text-lg font-bold text-on-surface leading-snug">{title}</h3>
          <p className="mt-1 text-sm text-on-surface-variant max-w-2xl">{body}</p>
          {hint && <p className="mt-1 text-sm text-on-surface-variant max-w-2xl">{hint}</p>}
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <Link
              href={primary.href}
              className="h-10 px-4 inline-flex items-center gap-2 rounded-lg bg-primary-container text-on-primary-container text-sm font-bold hover:bg-primary transition-colors"
            >
              {primary.icon}{primary.label} {!primary.icon && <ArrowRight className="w-4 h-4" />}
            </Link>
            {secondary && (
              <Link href={secondary.href} className="h-10 px-3 inline-flex items-center rounded-lg text-sm font-semibold text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors">
                {secondary.label}
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

/* ------------------------------------------------------------------- role skills */

type SkillStatus = { label: string; cls: string; icon: typeof CheckCircle2 }

const STATUS: Record<string, SkillStatus> = {
  waiting: { label: "Lessons coming soon", cls: "text-amber-300 bg-amber-400/10", icon: Clock },
  already_strong: { label: "Already proven", cls: "text-emerald-300 bg-emerald-400/10", icon: CheckCircle2 },
  needs_validation: { label: "Almost there", cls: "text-sky-300 bg-sky-400/10", icon: ShieldCheck },
  needs_learning: { label: "To learn", cls: "text-primary bg-primary/10", icon: BookOpen },
  needs_assessment: { label: "Not checked yet", cls: "text-on-surface-variant bg-surface-container-high", icon: CircleDashed },
}

/** The heading names what the goal is: a technology goal has no role, an exam has a
 *  syllabus (first-learner walkthrough, 10.3). */
function skillsHeading(goalType: string | null): string {
  if (goalType === "skill_enhancement") return "What this track covers"
  if (goalType === "certification") return "What this exam covers"
  return "What this role needs"
}

export function RoleSkills({ path, waitingIds }: { path: GoalPath; waitingIds: Set<string> }) {
  const total = path.requirements.length
  const onPraxis = path.gaps.length
  const shown = path.gaps.filter((g) => g.status === "already_strong").length
  const statusOf = (g: GoalSkillGap) =>
    g.status === "already_strong" ? STATUS.already_strong
      : waitingIds.has(g.skill_id) ? STATUS.waiting
        : STATUS[g.status] || STATUS.needs_assessment
  const must = path.gaps.filter((g) => g.priority === "high")
  const nice = path.gaps.filter((g) => g.priority !== "high")
  const grouped = must.length > 0 && nice.length > 0

  return (
    <section className={`${card} p-5 sm:p-6 space-y-5`}>
      <div className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base font-bold text-on-surface">{skillsHeading(path.goal_type)}</h2>
          <span className="text-xs text-on-surface-variant">
            {onPraxis} of {total} skill{total === 1 ? "" : "s"} on Praxis{shown > 0 ? ` · ${shown} already proven` : ""}
          </span>
        </div>
        {total > 0 && (
          <div className="h-1.5 rounded-full bg-surface-container-highest overflow-hidden flex" aria-hidden>
            <div className="h-full bg-emerald-400" style={{ width: `${(shown / total) * 100}%` }} />
            <div className="h-full bg-primary/50" style={{ width: `${((onPraxis - shown) / total) * 100}%` }} />
          </div>
        )}
      </div>

      {onPraxis === 0 ? (
        <p className="text-sm text-on-surface-variant">
          None of the skills in this role are on Praxis yet — they&apos;re listed below.
        </p>
      ) : (
        <div className="space-y-4">
          {grouped ? (
            <>
              <SkillGroup title="Must-have" gaps={must} statusOf={statusOf} />
              <SkillGroup title="Nice to have" gaps={nice} statusOf={statusOf} />
            </>
          ) : (
            <SkillGroup gaps={path.gaps} statusOf={statusOf} />
          )}
        </div>
      )}
    </section>
  )
}

function SkillGroup({ title, gaps, statusOf }: {
  title?: string
  gaps: GoalSkillGap[]
  statusOf: (g: GoalSkillGap) => SkillStatus
}) {
  return (
    <div>
      {title && <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-on-surface-variant">{title}</p>}
      <ul className="divide-y divide-outline-variant/15 rounded-xl border border-outline-variant/15 overflow-hidden">
        {gaps.map((g) => {
          const st = statusOf(g)
          const Icon = st.icon
          return (
            <li key={g.skill_id} className="flex items-center justify-between gap-3 px-3.5 py-3 bg-surface/40">
              <span className="text-sm font-medium text-on-surface min-w-0 truncate">{g.skill_name}</span>
              <span className={`shrink-0 inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold ${st.cls}`}>
                <Icon className="w-3 h-3" /> {st.label}
              </span>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

/* ------------------------------------------------------------------------- the plan */

export function PlanList({ items, skipped }: { items: GoalPathItem[]; skipped: GoalPathItem[] }) {
  if (items.length === 0 && !skipped.some((i) => i.removed_lessons?.length)) return null
  const lessonCount = items.filter((i) => i.lesson_id).length
  const removed = skipped.flatMap((i) => i.removed_lessons ?? [])
  return (
    <section className={`${card} p-5 sm:p-6 space-y-3`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-base font-bold text-on-surface">Your plan</h2>
        {lessonCount > 0 && (
          <span className="text-xs text-on-surface-variant">{lessonCount} lesson{lessonCount === 1 ? "" : "s"}</span>
        )}
      </div>
      {removed.length > 0 && (
        <p className="text-sm text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          We skipped {removed.length} lesson{removed.length === 1 ? "" : "s"} you already know.
        </p>
      )}
      {items.length > 0 && (
        <ol className="divide-y divide-outline-variant/15 rounded-xl border border-outline-variant/15 overflow-hidden">
          {items.map((i, idx) => <PlanRow key={i.id} item={i} index={idx} />)}
        </ol>
      )}
      {removed.length > 0 && (
        <details className="group">
          <summary className="cursor-pointer select-none list-none inline-flex items-center gap-1 text-xs text-on-surface-variant hover:text-on-surface">
            <ChevronDown className="w-3.5 h-3.5 transition-transform group-open:rotate-180" /> Show skipped lessons
          </summary>
          <ul className="mt-2 divide-y divide-outline-variant/15 rounded-xl border border-outline-variant/15 overflow-hidden opacity-80">
            {removed.map((l) => (
              <li key={l.id}>
                <Link href={`/learn/lessons/${l.id}`} className="block px-3.5 py-3 text-sm text-on-surface bg-surface/40 hover:bg-surface-container transition-colors">{l.title}</Link>
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  )
}

function PlanRow({ item, index }: { item: GoalPathItem; index?: number }) {
  const validate = item.action === "validate"
  const done = item.status === "completed"
  const title = validate ? `Practice ${item.skill_name ?? "this skill"}` : item.lesson_title || item.title
  const href = item.lesson_id ? `/learn/lessons/${item.lesson_id}`
    : validate && item.practice_lesson_id ? lessonStepHref(item.practice_lesson_id, "quiz") : null
  const body = (
    <div className="flex items-center gap-3 px-3.5 py-3">
      <span className="w-6 h-6 rounded-full bg-surface-container-high text-[11px] font-semibold text-on-surface-variant flex items-center justify-center shrink-0">
        {index != null && !done ? index + 1 : <CheckCircle2 className="w-3.5 h-3.5 text-emerald-300" />}
      </span>
      <div className="flex-1 min-w-0">
        <div className="text-sm text-on-surface font-medium truncate">{title}{done && <span className="sr-only"> (done)</span>}</div>
        {validate && (
          <div className="text-[11px] text-on-surface-variant mt-0.5">Good start. A few more right answers and you can skip these lessons.</div>
        )}
        {!validate && item.skill_name && !sameText(item.skill_name, item.lesson_title || item.title) && (
          <div className="text-[11px] text-on-surface-variant mt-0.5">{item.skill_name}</div>
        )}
      </div>
      {item.week_number ? <span className="text-[11px] text-on-surface-variant shrink-0">Week {item.week_number}</span> : null}
      {href && <ArrowRight className="w-4 h-4 text-on-surface-variant/60 shrink-0" />}
    </div>
  )
  // Only a real lesson or quiz is clickable; linking anything else somewhere plausible would mislead.
  return (
    <li>
      {href ? (
        <Link href={href} className="block bg-surface/40 hover:bg-surface-container transition-colors">{body}</Link>
      ) : (
        <div className="bg-surface/40">{body}</div>
      )}
    </li>
  )
}

/* ------------------------------------------------------- not on Praxis (unmapped) */

/** Presentation-only split. People skills are real requirements, but listing "Collaboration"
 *  next to "System Design" under "not on Praxis yet" read as a catalogue failure. */
const SOFT_SKILL = /\b(communicat|collaborat|teamwork|team player|problem[- ]solving|leadership|lead(ing)? teams?|stakeholder|ownership|mentor|interpersonal|time management|adaptab|critical thinking|presentation|negotiat|attention to detail|self[- ]motivat|work ethic|customer focus|empathy)/i

export function NotOnPraxis({ requirements, defaultOpen = false }: {
  requirements: GoalRequirement[]
  /** The journey shows the WHOLE target, so it renders this open; /goal keeps it folded. */
  defaultOpen?: boolean
}) {
  if (requirements.length === 0) return null
  const soft = requirements.filter((r) => SOFT_SKILL.test(r.label))
  const technical = requirements.filter((r) => !SOFT_SKILL.test(r.label))
  return (
    <details open={defaultOpen} className={`${card} group`} data-testid="not-on-praxis">
      <summary className="cursor-pointer select-none list-none flex items-center justify-between gap-3 px-5 sm:px-6 py-4">
        <span>
          <span className="block text-sm font-semibold text-on-surface">
            {requirements.length} more thing{requirements.length === 1 ? "" : "s"} this role mentions
          </span>
          <span className="block text-xs text-on-surface-variant mt-0.5">Praxis doesn&apos;t teach these yet</span>
        </span>
        <ChevronDown className="w-4 h-4 text-on-surface-variant transition-transform group-open:rotate-180 shrink-0" />
      </summary>
      <div className="px-5 sm:px-6 pb-5 space-y-4">
        <p className="text-xs text-on-surface-variant">
          We&apos;ve noted these so the team can add lessons. They aren&apos;t part of your plan for now.
        </p>
        {technical.length > 0 && <ChipGroup title="Technical" items={technical} />}
        {soft.length > 0 && (
          <ChipGroup
            title="People skills"
            items={soft}
            note="Built mostly on the job. Lucy can help you practise talking about them in interviews."
          />
        )}
      </div>
    </details>
  )
}

function ChipGroup({ title, items, note }: { title: string; items: GoalRequirement[]; note?: string }) {
  return (
    <div>
      <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-on-surface-variant">{title}</p>
      <div className="flex flex-wrap gap-1.5">
        {items.map((r) => (
          <span key={r.label} className="text-xs px-2.5 py-1 rounded-full border border-outline-variant/30 text-on-surface-variant">
            {r.label}
          </span>
        ))}
      </div>
      {note && <p className="mt-2 text-[11px] text-on-surface-variant/80 flex items-center gap-1.5"><Sparkles className="w-3 h-3" />{note}</p>}
    </div>
  )
}
