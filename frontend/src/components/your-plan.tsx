// Praxis924 — "Your Plan": the next few days (ADR 0030 S4). © 2026 Jayant Singh. All Rights Reserved.
"use client"

/**
 * The middle horizon. Its ONE question: *"what are the next few days?"*
 *
 *   Today's Mission → today · **Your Plan** → the next few days · Learning Journey → the map
 *
 * Deliberately quiet: the Mission above it owns today's action, so this section states
 * and never competes. Bound by ADR 0030:
 * - **JS-1** — no past date ever appears, so nothing can be missed and no one is late.
 *   There is no "due", "overdue" or "behind" anywhere in this file.
 * - **JS-4/JS-7** — the API returns semantic `reason_codes`; `explainPlanItem` is the
 *   only place they become language, and it never invents.
 * - **D5** — future items are *recommendations*, never promises.
 */
import { useEffect, useState } from "react"
import Link from "next/link"
import { BookOpen, Repeat, Swords } from "lucide-react"
import { learnerService, LearnerPlan, PlanItem } from "../services/learner-service"
import { PLAN, explainPlanItem } from "../lib/lucy-voice"

const ICONS = { lesson: BookOpen, review: Repeat, checkpoint: Swords } as const

function dayLabel(iso: string, isToday: boolean): string {
  if (isToday) return PLAN.today
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString(undefined, {
    weekday: "short", month: "short", day: "numeric", timeZone: "UTC",
  })
}

function href(item: PlanItem): string | null {
  if (item.lesson_id) return `/learn/lessons/${item.lesson_id}`
  return null   // a checkpoint without a lesson anchor stays text — never a dead link
}

export function YourPlan() {
  const [plan, setPlan] = useState<LearnerPlan | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let cancelled = false
    learnerService.getPlan()
      .then((p) => { if (!cancelled) setPlan(p) })
      .catch(() => { if (!cancelled) setFailed(true) })
    return () => { cancelled = true }
  }, [])

  // Silent-absent: the Mission and the Journey both still answer their own questions,
  // so a failed middle horizon must not shout.
  if (failed || !plan || plan.days.length === 0) return null

  return (
    <section aria-label={PLAN.heading} className="rounded-2xl border border-[#3a4a40]/15 bg-[#18221d]/40 p-4 sm:p-5">
      <div className="flex items-baseline justify-between gap-3 flex-wrap mb-3">
        <h3 className="text-xs font-bold text-primary tracking-wider uppercase">{PLAN.heading}</h3>
        {plan.confidence === "warming_up" && (
          <p className="text-xs text-on-surface-variant/80">{PLAN.warmingUp}</p>
        )}
      </div>

      <ol className="space-y-2">
        {plan.days.map((day) => (
          <li key={day.date} className="flex flex-col sm:flex-row sm:items-start gap-1 sm:gap-4">
            {/* Date rail: fixed width on desktop so the days line up and scan vertically. */}
            <span className={`text-xs shrink-0 sm:w-28 pt-1.5 ${day.is_today ? "text-primary font-bold" : "text-on-surface-variant"}`}>
              {dayLabel(day.date, day.is_today)}
            </span>
            <div className="flex-1 min-w-0 space-y-1.5">
              {day.items.map((item, idx) => {
                const Icon = ICONS[item.kind] ?? BookOpen
                const because = explainPlanItem(item.reason_codes)
                const to = href(item)
                const body = (
                  <div className={`px-3 py-2 rounded-xl border transition-colors ${
                    day.is_today ? "border-primary/30 bg-primary/5" : "border-[#3a4a40]/20 hover:border-primary/25"
                  }`}>
                    <div className="flex items-center gap-2 min-w-0">
                      <Icon className="w-3.5 h-3.5 text-on-surface-variant/70 shrink-0" />
                      <span className="text-sm text-on-surface truncate">{item.title}</span>
                      <span className="text-xs text-on-surface-variant/70 shrink-0 ml-auto">~{item.est_minutes}m</span>
                    </div>
                    {because && (
                      <p className="text-xs text-on-surface-variant/80 mt-1 line-clamp-2">{because}</p>
                    )}
                  </div>
                )
                return to ? (
                  <Link key={`${day.date}-${idx}`} href={to} className="block">{body}</Link>
                ) : (
                  <div key={`${day.date}-${idx}`}>{body}</div>
                )
              })}
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}
