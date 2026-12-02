// Praxis924 — "Your Plan": the next few days (ADR 0030 S4). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
"use client"

/**
 * The middle horizon, and a LIST — not a card gallery.
 *
 * The page answers one question: *"what should I learn next?"* (owner, 2026-08-06).
 * This section is Level 2 of three — Today's Mission, **Your Plan**, Roadmap — and all
 * three must fit the first desktop viewport, so every pixel here is spent deliberately:
 *
 * - **~48px rows.** The previous card-per-day layout cost ~95px each and pushed the
 *   roadmap below the fold on the very page a learner opens to see the roadmap.
 * - **Lucy speaks only for the SELECTED row.** A reason under every row read as
 *   repetition; one reason, on demand, reads as a mentor answering a question.
 * - **No nested calendar.** Rhythm is a support widget and now sits after the roadmap.
 *
 * ADR 0030 bindings are unchanged: JS-1 (no past date — "due"/"overdue"/"behind" appear
 * nowhere), JS-4/JS-7 (semantic codes in, Lucy translating out, never inventing), D5
 * (recommendations, never promises).
 */
import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { BookOpen, Repeat, Swords } from "lucide-react"
import { learnerService, LearnerPlan, PlanItem } from "../services/learner-service"
import { PLAN, explainPlanSequence } from "../lib/lucy-voice"

const ICONS = { lesson: BookOpen, review: Repeat, checkpoint: Swords } as const
const DEFAULT_DAYS = 3

function dayLabel(iso: string, isToday: boolean): string {
  if (isToday) return PLAN.today
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10)
  if (iso === tomorrow) return "Tomorrow"
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString(undefined, { weekday: "long", timeZone: "UTC" })
}

export function YourPlan() {
  const router = useRouter()
  const [plan, setPlan] = useState<LearnerPlan | null>(null)
  const [failed, setFailed] = useState(false)
  const [expanded, setExpanded] = useState(false)
  const [selected, setSelected] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    learnerService.getPlan()
      .then((p) => { if (!cancelled) setPlan(p) })
      .catch(() => { if (!cancelled) setFailed(true) })
    return () => { cancelled = true }
  }, [])

  // Silent-absent: the Mission above and the roadmap below still answer for themselves.
  if (failed || !plan || plan.days.length === 0) return null

  const shown = expanded ? plan.days : plan.days.slice(0, DEFAULT_DAYS)
  const hidden = plan.days.length - shown.length
  const flat = shown.flatMap((d) => d.items.map((item) => ({ day: d, item })))
  const becauses = explainPlanSequence(flat.map((f) => f.item))
  const showEffort = plan.confidence === "confident"

  const open = (item: PlanItem) => {
    if (item.lesson_id) router.push(`/learn/lessons/${item.lesson_id}`)
  }

  return (
    <section aria-label={PLAN.heading} className="rounded-xl border border-[#3a4a40]/15 bg-[#18221d]/40 px-3 py-2.5">
      <h3 className="text-[10px] font-bold text-primary tracking-wider uppercase mb-1.5">{PLAN.heading}</h3>

      <ul className="divide-y divide-[#3a4a40]/15">
        {flat.map(({ day, item }, i) => {
          const Icon = ICONS[item.kind] ?? BookOpen
          const key = `${day.date}-${i}`
          const isSelected = selected === key
          const because = becauses[i]
          const firstOfDay = i === 0 || flat[i - 1].day.date !== day.date
          return (
            <li key={key}>
              {/* One ~48px row. Clicking selects (reveals the reason); the action inside
                  the revealed area navigates — so the quiet list stays quiet. */}
              <button
                type="button"
                onClick={() => setSelected(isSelected ? null : key)}
                className="w-full flex items-center gap-2.5 py-2 text-left group"
              >
                <span className={`text-[10px] uppercase tracking-wider w-20 shrink-0 ${day.is_today ? "text-primary" : "text-on-surface-variant/60"}`}>
                  {firstOfDay ? dayLabel(day.date, day.is_today) : ""}
                </span>
                <Icon className="w-3.5 h-3.5 text-on-surface-variant/60 shrink-0" />
                <span className={`text-sm truncate ${day.is_today ? "text-on-surface" : "text-on-surface-variant"} group-hover:text-on-surface transition-colors`}>
                  {item.title}
                </span>
                {showEffort && (
                  <span className="text-[11px] text-on-surface-variant/60 shrink-0 ml-auto">~{item.est_minutes}m</span>
                )}
              </button>

              {isSelected && (
                <div className="pl-[6.4rem] pb-2 -mt-0.5 flex items-center gap-3 flex-wrap animate-fade">
                  {because && <p className="text-xs text-on-surface-variant/80">{because}</p>}
                  {item.lesson_id && (
                    <button
                      onClick={() => open(item)}
                      className="text-xs font-bold text-primary hover:underline shrink-0"
                    >
                      Open
                    </button>
                  )}
                </div>
              )}
            </li>
          )
        })}
      </ul>

      {hidden > 0 && !expanded && (
        <button
          onClick={() => setExpanded(true)}
          className="mt-1.5 text-[11px] text-on-surface-variant/70 hover:text-primary transition-colors"
        >
          Show next {hidden} day{hidden === 1 ? "" : "s"}
        </button>
      )}
    </section>
  )
}
