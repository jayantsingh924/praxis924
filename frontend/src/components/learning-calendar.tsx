// Praxis924 — "Your Rhythm" learning calendar (LJX Phase D). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
"use client"

/**
 * The journey through TIME, under the journey through content (owner Q1: Learning
 * Journey page, below the roadmap, collapsed by default). One question per section:
 * "mera rhythm kya hai?" — what happened, when, and what falls due.
 *
 * ⚠️ RULING REVERSED 2026-08-08 (ADR 0031 Am.3 R2). This was an EVIDENCE VIEWER — a day
 * showed facts and nothing more. It is now **navigation**: *"calendar time navigation
 * hai, progress performance hai."* Selecting a day still shows only facts, but it also
 * asks the Journey Explorer to reveal the path that day belongs to. It still owns no
 * CTA of its own, so the page keeps its single call to action.
 *
 * Rules this component is bound by (owner rulings 2026-08-06, R2 excepted):
 * - Three canonical markers ONLY: ● completed · ▲ review due · ★ milestone.
 *   No XP, streaks, badges, decorations — and NO pressure copy: the calendar states
 *   facts, it never scolds a gap (Lucy laws).
 * - ‹ › month navigation from v1, current month default (Q3); the same compact grid
 *   at 375px (Q4).
 * - Empty days are absent from the payload — absence is silence; an empty month
 *   renders an honest quiet line, never invented activity.
 */
import { useCallback, useEffect, useState } from "react"
import { ChevronDown, ChevronLeft, ChevronRight } from "lucide-react"
import { progressService, LearningCalendar as CalendarData, CalendarDay } from "../services/progress-service"

const WEEKDAYS = ["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"]

function monthLabel(month: string): string {
  const [y, m] = month.split("-").map(Number)
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString(undefined, { month: "long", year: "numeric", timeZone: "UTC" })
}

function shiftMonth(month: string, delta: number): string {
  const [y, m] = month.split("-").map(Number)
  const d = new Date(Date.UTC(y, m - 1 + delta, 1))
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}`
}

function currentMonth(): string {
  const now = new Date()
  return `${now.getUTCFullYear()}-${String(now.getUTCMonth() + 1).padStart(2, "0")}`
}

function todayISO(): string {
  return new Date().toISOString().slice(0, 10)
}

export function LearningCalendar({ onDaySelected }: { onDaySelected?: (day: CalendarDay) => void } = {}) {
  // Open by default. Collapsed-by-default made sense when this sat under a long roadmap
  // as a secondary view; in the Journey's rail it is one of two things in the column,
  // and a learner had to open it before it could tell them anything. Collapsing is still
  // theirs to do — this is only the starting state, not a forced one.
  const [open, setOpen] = useState(true)
  const [month, setMonth] = useState(currentMonth)
  const [data, setData] = useState<CalendarData | null>(null)
  const [loading, setLoading] = useState(false)
  const [failed, setFailed] = useState(false)
  const [selected, setSelected] = useState<CalendarDay | null>(null)

  const load = useCallback(async (m: string) => {
    setLoading(true)
    setFailed(false)
    setSelected(null)
    try {
      setData(await progressService.calendar(m))
    } catch {
      setFailed(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (open) load(month)
  }, [open, month, load])

  const [y, m] = month.split("-").map(Number)
  const firstDow = new Date(Date.UTC(y, m - 1, 1)).getUTCDay()
  const daysInMonth = new Date(Date.UTC(y, m, 0)).getUTCDate()
  const byDate = new Map((data?.days ?? []).map((d) => [d.date, d]))
  const hasFacts = (data?.days.length ?? 0) > 0
  const today = todayISO()

  return (
    <section className="rounded-xl border border-outline-variant/15">
      <button
        className="w-full flex items-center justify-between px-3 py-2 text-left"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
      >
        <span className="text-xs text-on-surface-variant">Your rhythm</span>
        <ChevronDown className={`w-4 h-4 text-on-surface-variant transition-transform duration-300 ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div className="px-3 pb-3 animate-fade">
          {/* Month header + ‹ › navigation (Q3) */}
          <div className="flex items-center justify-between mb-3">
            <p className="text-sm text-on-surface font-medium">{monthLabel(month)}</p>
            <div className="flex items-center gap-1">
              <button onClick={() => setMonth((mo) => shiftMonth(mo, -1))} aria-label="Previous month"
                className="p-1.5 rounded-lg text-on-surface-variant hover:bg-track transition-colors">
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button onClick={() => setMonth((mo) => shiftMonth(mo, 1))} aria-label="Next month"
                className="p-1.5 rounded-lg text-on-surface-variant hover:bg-track transition-colors">
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>

          {loading ? (
            <div className="h-48 rounded-xl bg-surface-container-highest/40 animate-pulse" />
          ) : failed ? (
            <p className="text-sm text-on-surface-variant">
              Couldn&apos;t load this month.{" "}
              <button onClick={() => load(month)} className="text-primary hover:underline">Try again</button>
            </p>
          ) : (
            <>
              <div className="grid grid-cols-7 gap-1 text-center">
                {WEEKDAYS.map((d) => (
                  <span key={d} className="text-[10px] text-on-surface-variant/70 py-1">{d}</span>
                ))}
                {Array.from({ length: firstDow }, (_, i) => <span key={`pad-${i}`} />)}
                {Array.from({ length: daysInMonth }, (_, i) => {
                  const iso = `${month}-${String(i + 1).padStart(2, "0")}`
                  const day = byDate.get(iso)
                  const isToday = iso === today
                  const isSelected = selected?.date === iso
                  return (
                    <button
                      key={iso}
                      onClick={() => {
                        const next = day && !isSelected ? day : null
                        setSelected(next)
                        // Navigation (R2): the page maps this day's work to a path and
                        // reveals it. The calendar itself still links to nothing.
                        if (next) onDaySelected?.(next)
                      }}
                      disabled={!day}
                      className={`min-h-[40px] rounded-lg flex flex-col items-center justify-center gap-0.5 text-xs transition-colors ${
                        isSelected ? "bg-primary/15 border border-primary/40"
                          : day ? "hover:bg-track cursor-pointer"
                          : "cursor-default"
                      } ${isToday ? "outline outline-1 outline-primary/50" : ""}`}
                    >
                      <span className={day ? "text-on-surface" : "text-on-surface-variant/50"}>{i + 1}</span>
                      {day && (
                        <span className="flex items-center gap-0.5 leading-none">
                          {day.completed > 0 && <span className="w-1.5 h-1.5 rounded-full bg-primary inline-block" />}
                          {day.reviews_due > 0 && <span className="text-[8px] text-tertiary">▲</span>}
                          {day.milestones > 0 && <span className="text-[8px] text-tertiary">★</span>}
                        </span>
                      )}
                    </button>
                  )
                })}
              </div>

              {/* Legend — the three canonical markers, nothing else (Q2) */}
              <p className="text-[10px] text-on-surface-variant/70 mt-3 flex items-center gap-3 flex-wrap">
                <span className="inline-flex items-center gap-1"><span className="w-1.5 h-1.5 rounded-full bg-primary inline-block" /> Completed</span>
                <span className="text-tertiary">▲ Review due</span>
                <span className="text-tertiary">★ Milestone</span>
              </p>

              {/* Fact panel — an inline strip, not a floating overlay (the containing-
                  block trap): recorded facts only, NO links out (evidence-viewer rule). */}
              {selected && (
                <div className="mt-3 p-3 rounded-xl border border-outline-variant/20 bg-surface-container-low text-xs space-y-1 animate-fade">
                  <p className="text-on-surface font-medium">
                    {new Date(selected.date + "T00:00:00Z").toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric", timeZone: "UTC" })}
                  </p>
                  {selected.completed > 0 && (
                    <p className="text-on-surface-variant">
                      Completed: {selected.completed_titles.join(", ")}
                      {selected.completed > selected.completed_titles.length &&
                        ` +${selected.completed - selected.completed_titles.length} more`}
                    </p>
                  )}
                  {selected.reviews_due > 0 && (
                    <p className="text-on-surface-variant">
                      Review due: {selected.review_titles.join(", ")}
                      {selected.reviews_due > selected.review_titles.length &&
                        ` +${selected.reviews_due - selected.review_titles.length} more`}
                    </p>
                  )}
                  {selected.milestones > 0 && (
                    <p className="text-on-surface-variant">
                      {selected.milestones} skill milestone{selected.milestones === 1 ? "" : "s"} reached
                    </p>
                  )}
                </div>
              )}

              {!hasFacts && (
                <p className="text-sm text-on-surface-variant mt-3">Nothing recorded this month yet.</p>
              )}
            </>
          )}
        </div>
      )}
    </section>
  )
}
