// Praxis924 — "Your Plan": the next few days (ADR 0030 S4). © 2026 Jayant Singh. All Rights Reserved.
"use client"

/**
 * The middle horizon. Its ONE question: *"what are the next few days?"*
 *
 *   Today's Mission → today · **Your Plan** → the next few days · Roadmap → the map
 *
 * Owner review (2026-08-06) reshaped this from a planner into an assistant:
 * - **Activity first, date second.** A date rail made this read as a second roadmap.
 *   The learner cares what they'll DO; the day is a label on it.
 * - **Compact by default** — today plus the next two study days; the rest expands. A
 *   seven-row block pushed the real roadmap below the fold and duplicated it.
 * - **Lucy says each reason once** (`explainPlanSequence`) — the same three clauses on
 *   five rows is a form letter, not a mentor.
 * - **Effort renders only when it was measured.** `~3m` on every row is decoration; a
 *   number we never observed is worse than no number (Article V).
 * - **Rhythm is a supporting detail of the plan**, folded in here rather than standing
 *   beside it as a rival module.
 *
 * Bound by ADR 0030: JS-1 (no past date, so nothing can be missed — the words "due",
 * "overdue", "behind" appear nowhere in this file), JS-4/JS-7 (semantic codes in, Lucy
 * translating out, never inventing), D5 (recommendations, never promises).
 */
import { useEffect, useState } from "react"
import Link from "next/link"
import { BookOpen, Repeat, Swords } from "lucide-react"
import { learnerService, LearnerPlan, PlanItem } from "../services/learner-service"
import { PLAN, explainPlanSequence } from "../lib/lucy-voice"
import { LearningCalendar } from "./learning-calendar"

const ICONS = { lesson: BookOpen, review: Repeat, checkpoint: Swords } as const
const DEFAULT_DAYS = 3          // today + the next two study days

function dayLabel(iso: string, isToday: boolean): string {
  if (isToday) return PLAN.today
  const d = new Date(`${iso}T00:00:00Z`)
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10)
  if (iso === tomorrow) return "Tomorrow"
  return d.toLocaleDateString(undefined, { weekday: "long", timeZone: "UTC" })
}

function href(item: PlanItem): string | null {
  // A checkpoint with no lesson anchor stays text — never a dead link.
  return item.lesson_id ? `/learn/lessons/${item.lesson_id}` : null
}

export function YourPlan() {
  const [plan, setPlan] = useState<LearnerPlan | null>(null)
  const [failed, setFailed] = useState(false)
  const [expanded, setExpanded] = useState(false)

  useEffect(() => {
    let cancelled = false
    learnerService.getPlan()
      .then((p) => { if (!cancelled) setPlan(p) })
      .catch(() => { if (!cancelled) setFailed(true) })
    return () => { cancelled = true }
  }, [])

  // Silent-absent: the Mission above and the roadmap below still answer their own
  // questions, so a failed middle horizon must not shout.
  if (failed || !plan || plan.days.length === 0) return null

  const shown = expanded ? plan.days : plan.days.slice(0, DEFAULT_DAYS)
  const hidden = plan.days.length - shown.length
  // Flatten in render order so a reason is spoken once across the whole plan.
  const flat = shown.flatMap((d) => d.items.map((i) => ({ day: d, item: i })))
  const becauses = explainPlanSequence(flat.map((f) => f.item))
  // Effort is shown only when Mentor OS actually measured it (owner: real or gone).
  const showEffort = plan.confidence === "confident"

  let k = -1
  return (
    <section aria-label={PLAN.heading} className="rounded-2xl border border-[#3a4a40]/15 bg-[#18221d]/40 p-4 sm:p-5">
      <h3 className="text-xs font-bold text-primary tracking-wider uppercase mb-3">{PLAN.heading}</h3>

      <ol className="space-y-2">
        {shown.map((day) =>
          day.items.map((item, idx) => {
            k += 1
            const Icon = ICONS[item.kind] ?? BookOpen
            const because = becauses[k]
            const to = href(item)
            const body = (
              <div className={`px-3 py-2.5 rounded-xl border transition-colors ${
                day.is_today ? "border-primary/40 bg-primary/5" : "border-[#3a4a40]/20 hover:border-primary/25"
              }`}>
                {/* Activity first — the day is a small label above it, not a rail. */}
                <p className={`text-[10px] uppercase tracking-wider mb-0.5 ${day.is_today ? "text-primary" : "text-on-surface-variant/70"}`}>
                  {idx === 0 ? dayLabel(day.date, day.is_today) : " "}
                </p>
                <div className="flex items-center gap-2 min-w-0">
                  <Icon className="w-4 h-4 text-on-surface-variant/70 shrink-0" />
                  <span className={`truncate ${day.is_today ? "text-on-surface font-medium" : "text-on-surface"}`}>
                    {item.title}
                  </span>
                  {showEffort && (
                    <span className="text-xs text-on-surface-variant/70 shrink-0 ml-auto">~{item.est_minutes}m</span>
                  )}
                </div>
                {because && (
                  <p className="text-xs text-on-surface-variant/80 mt-1 line-clamp-2">{because}</p>
                )}
              </div>
            )
            return (
              <li key={`${day.date}-${idx}`}>
                {to ? <Link href={to} className="block">{body}</Link> : body}
              </li>
            )
          }),
        )}
      </ol>

      {hidden > 0 && !expanded && (
        <button
          onClick={() => setExpanded(true)}
          className="mt-3 text-xs text-on-surface-variant hover:text-primary transition-colors"
        >
          Show next {hidden} day{hidden === 1 ? "" : "s"}
        </button>
      )}

      {/* Rhythm is a supporting detail OF the plan — not a module beside it. */}
      <div className="mt-4 pt-3 border-t border-[#3a4a40]/15">
        {plan.confidence === "warming_up" && (
          <p className="text-xs text-on-surface-variant/80 mb-2">{PLAN.warmingUp}</p>
        )}
        <LearningCalendar />
      </div>
    </section>
  )
}
