// Praxis924 — The Journey: one spine, the learner's story (J1/J2). © 2026 Jayant Singh. All Rights Reserved.
"use client"

/**
 * The v5-approved philosophy, implemented (never the pixels — owner's condition):
 * - ONE spine runs the page: settled past above, THE CHAPTER on the line, the
 *   future flowing out of it. No sections, no cards, no hero/journey boundary.
 * - The learner reads their story in TENSE: identity lines (owner-authored
 *   curriculum assets) speak as "You build…", futures as "You'll…". Absent line ⇒
 *   silence (Article V) — never invented copy.
 * - Exactly ONE call to action on the page: `Continue →` (text, not a button).
 *   Today's steps render as narrative lines — no per-item CTAs, no skip chrome
 *   (ADR 0031 Am.1 rule 3: the Dashboard owns the decision surface).
 * - ONE motion: the breathing dot. Everything else is still.
 * - Scroll memory: the page opens at the chapter (deep-links win over it).
 * - Never "Week N", never backend nouns, never a completion state — the page
 *   closes with "The journey continues…".
 */
import { useEffect, useLayoutEffect, useRef, useState } from "react"
import Link from "next/link"
import { LearnerState } from "../services/learner-service"
import { Mission } from "../services/mentor-service"
import { STORY } from "../lib/lucy-voice"

type Stop = LearnerState["journey"][number]

function splitJourney(stops: Stop[], currentPathName: string | null) {
  // The chapter is the named current path; else the first unfinished one; else the
  // last. The list is the WHOLE track, so there is always a road behind and ahead —
  // a single-path leaf used to render a "journey" with neither.
  let idx = currentPathName ? stops.findIndex((s) => s.name === currentPathName) : -1
  if (idx < 0) idx = stops.findIndex((s) => !s.completed)
  if (idx < 0) idx = stops.length - 1
  return { past: stops.slice(0, Math.max(0, idx)), current: stops[idx] ?? null, future: stops.slice(idx + 1) }
}

/** The gently-curved rail (J2): measured after layout, drawn through the real dot
 *  positions with a soft alternating lean — never a mechanical rule. */
function useRail(container: React.RefObject<HTMLDivElement | null>, deps: unknown[]) {
  const [d, setD] = useState<{ lit: string; thin: string; h: number }>({ lit: "", thin: "", h: 0 })
  useLayoutEffect(() => {
    const el = container.current
    if (!el) return
    const draw = () => {
      const dots = Array.from(el.querySelectorAll<HTMLElement>("[data-dot]"))
      if (dots.length < 2) return
      const base = el.getBoundingClientRect()
      const pts = dots.map((n) => {
        const r = n.getBoundingClientRect()
        return { x: r.left - base.left + r.width / 2, y: r.top - base.top + r.height / 2, here: n.dataset.dot === "here" }
      })
      const seg = (a: { x: number; y: number }, b: { x: number; y: number }, lean: number) =>
        ` C ${a.x + lean} ${a.y + (b.y - a.y) / 3}, ${b.x - lean} ${b.y - (b.y - a.y) / 3}, ${b.x} ${b.y}`
      // Travelled (lit) runs only UP TO the here-dot; everything after is a
      // hairline. With no past at all, nothing is lit — the journey is ahead.
      let reachedHere = pts[0].here
      let lit = reachedHere ? "" : `M ${pts[0].x} ${pts[0].y}`
      let thin = reachedHere ? `M ${pts[0].x} ${pts[0].y}` : ""
      for (let i = 1; i < pts.length; i++) {
        const lean = i % 2 ? 7 : -7
        if (!reachedHere) {
          lit += seg(pts[i - 1], pts[i], lean)
          if (pts[i].here) { reachedHere = true; thin = `M ${pts[i].x} ${pts[i].y}` }
        } else thin += seg(pts[i - 1], pts[i], lean)
      }
      if (!reachedHere) thin = ""
      setD({ lit, thin, h: el.scrollHeight })
    }
    draw()
    const ro = new ResizeObserver(draw)
    ro.observe(el)
    return () => ro.disconnect()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return d
}

export function JourneyStory({ lstate, mission }: { lstate: LearnerState; mission: Mission | null }) {
  const wrap = useRef<HTMLDivElement>(null)
  const chapterRef = useRef<HTMLElement>(null)

  const currentPathName = lstate.resume.current_lesson?.path?.name ?? null
  // Fall back to `unlocks` when `journey` is absent: during a rolling deploy the
  // frontend can be newer than the API for a few seconds, and a blank page is a
  // worse answer than a shorter road. Same shape, leaf-scoped instead of
  // track-scoped. (Found when a stale backend served no `journey` at all.)
  const stops: Stop[] = lstate.journey?.length
    ? lstate.journey
    : (lstate.unlocks ?? []).map((u) => ({
        path: u.path, name: u.name, done: u.done ?? 0, total: u.total ?? 0,
        completed: u.completed, identity: u.identity ?? "", identity_future: u.identity_future ?? "",
      }))
  const { past, current, future } = splitJourney(stops, currentPathName)
  // "X is crossed" may only name a stop the learner ACTUALLY finished. Journey
  // stops are ordered curriculum, so the one just above can legitimately be
  // unfinished — claiming it as crossed is the same lie the tick bug told.
  const lastDone = [...past].reverse().find((s) => s.completed)
  const prevName = lastDone ? lastDone.name : ""

  const items = mission?.items ?? []
  const first = items.find((i) => i.state === "pending") ?? items[0] ?? null
  const rest = items.filter((i) => i !== first).slice(0, 2)
  const continueHref = first?.lesson_id ? `/learn/lessons/${first.lesson_id}` : "/learn"

  const rail = useRail(wrap, [past.length, future.length, current?.path, items.length])

  // Scroll memory (J2): open at the chapter; a real deep-link wins.
  useEffect(() => {
    if (window.location.hash) return
    const t = setTimeout(() => chapterRef.current?.scrollIntoView({ block: "start", behavior: "instant" as ScrollBehavior }), 60)
    return () => clearTimeout(t)
  }, [])

  if (!current) return null

  return (
    <div ref={wrap} className="relative pl-9 sm:pl-14 max-w-[820px] mx-auto pb-4">
      {/* the rail — travelled glows, ahead is a hairline */}
      <svg className="absolute left-0 top-0 w-6 pointer-events-none" width="24" height={rail.h || 4}
           viewBox={`0 0 24 ${rail.h || 4}`} preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <linearGradient id="jlit" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#0a6b4d" /><stop offset="1" stopColor="#10e0a0" />
          </linearGradient>
        </defs>
        {rail.lit && <path d={rail.lit} fill="none" stroke="url(#jlit)" strokeWidth="2.5" strokeLinecap="round"
                           style={{ filter: "drop-shadow(0 0 6px rgba(16,224,160,.15))" }} />}
        {rail.thin && <path d={rail.thin} fill="none" stroke="#26312b" strokeWidth="1.4" strokeLinecap="round" />}
      </svg>

      {/* ── the settled past ─────────────────────────────────────────── */}
      {past.map((p) => (
        <div key={p.path} className="relative pb-11">
          {/* The tick is EARNED, never positional. A stop that sits before the chapter
              but was never finished shows an open dot and its real count — the page
              may not congratulate the learner for work they did not do. */}
          <span data-dot className={`absolute -left-[30px] sm:-left-[46px] top-[5px] rounded-full flex items-center justify-center
                                     text-[8px] text-[#0e1210] ${p.completed
                                       ? "w-[14px] h-[14px] bg-[#0a6b4d]"
                                       : "w-[11px] h-[11px] mt-[2px] border border-on-surface-variant/40 bg-transparent"}`}>
            {p.completed ? "✓" : ""}
          </span>
          <p className="font-serif text-[17px] font-normal text-on-surface-variant m-0">{p.name}</p>
          {p.identity && <p className="font-serif text-[14px] text-on-surface-variant/60 mt-1">{p.identity}</p>}
          {p.total > 0 && (
            <p className="text-[11px] text-on-surface-variant/40 mt-1 tabular-nums">{p.done} of {p.total}</p>
          )}
        </div>
      ))}

      {/* ── THE CHAPTER — hero and current node are one thing ───────── */}
      <section ref={chapterRef} className="relative pt-1 pb-16 scroll-mt-24">
        <span data-dot="here" className="absolute -left-[34px] sm:-left-[50px] top-[10px] sm:top-[16px] w-[18px] h-[18px] sm:w-[22px] sm:h-[22px] rounded-full bg-primary j-breathe" />
        {/* The chapter is not beside the rail, it grows out of it. */}
        <span aria-hidden className="absolute -left-[18px] sm:-left-[28px] top-[18px] sm:top-[26px] w-[12px] sm:w-[22px] h-[2px] rounded-full
                                     bg-gradient-to-r from-primary to-transparent" />
        <h1 className="font-serif text-[clamp(28px,5.6vw,38px)] font-normal leading-[1.16] tracking-[-0.015em] text-on-surface m-0 text-balance">
          {current.name}.
        </h1>
        {STORY.crossed(prevName) && (
          <p className="font-serif text-[clamp(16px,3.4vw,19px)] text-on-surface-variant leading-relaxed mt-4 max-w-[42ch] text-balance">
            {STORY.crossed(prevName)}
          </p>
        )}
        {current.identity && (
          <p className="font-serif text-[15px] text-on-surface-variant/80 mt-3">{current.identity}</p>
        )}
        {first && STORY.observation(first.title) && (
          <p className="font-serif text-[18px] text-on-surface mt-8 max-w-[40ch]
                        before:content-[''] before:block before:w-9 before:h-px before:bg-primary before:mb-4">
            {STORY.observation(first.title)}
          </p>
        )}
        <Link href={continueHref}
              className="inline-flex items-center gap-2 mt-7 text-primary font-semibold text-[15px]
                         border-b border-primary/40 pb-0.5 hover:border-primary transition-colors w-max">
          {STORY.continueCta}
        </Link>

        {items.length > 0 && (
          <div className="mt-10 pl-5 border-l border-[#3a4a40]/25">
            <p className="text-[10px] tracking-[0.22em] uppercase text-on-surface-variant/70 mb-3 flex items-baseline gap-3">
              {STORY.todayLabel}
              <span className="tracking-[0.08em] text-on-surface-variant/50 tabular-nums normal-case">
                {current.done} / {current.total}
              </span>
            </p>
            {first && (
              <p className="flex gap-3.5 items-baseline py-1.5 text-[15.5px] text-on-surface">
                <span className="text-primary text-xs w-3.5 shrink-0">→</span>
                <span className="font-medium">{first.title}</span>
              </p>
            )}
            {rest.map((i) => (
              <p key={i.id} className="flex gap-3.5 items-baseline py-1.5 text-[15px] text-on-surface-variant/70">
                <span className="text-on-surface-variant/40 text-xs w-3.5 shrink-0">·</span>
                <span>{i.title}</span>
              </p>
            ))}
          </div>
        )}
      </section>

      {/* ── the future, in future tense — visible hope ──────────────── */}
      {future.slice(0, 3).map((f, i) => (
        <div key={f.path} className={`relative pb-10 ${i === 0 ? "" : i === 1 ? "opacity-80" : "opacity-65"}`}>
          <span data-dot className="absolute -left-[28px] sm:-left-[44px] top-[7px] w-[11px] h-[11px] rounded-full border border-on-surface-variant/60 bg-transparent" />
          <p className="font-serif text-[19px] font-normal text-on-surface/85 m-0 tracking-[-0.005em]">{f.name}</p>
          {f.identity_future && <p className="font-serif text-[14.5px] text-on-surface-variant/75 mt-1.5">{f.identity_future}</p>}
        </div>
      ))}

      {/* the road does not end — the last stop is unnamed, and that is the point */}
      <div className="relative mt-10">
        <span data-dot className="absolute -left-[26px] sm:-left-[42px] top-[8px] w-[7px] h-[7px] rounded-full bg-on-surface-variant/25" />
        <p className="font-serif text-sm text-on-surface-variant/45 tracking-wide pb-16 sm:pb-0">{STORY.ending}</p>
      </div>

      <style>{`
        .j-breathe { box-shadow: 0 0 0 6px rgba(16,224,160,.15), 0 0 28px rgba(16,224,160,.15);
                     animation: j-breathe 3.6s ease-in-out infinite; }
        @keyframes j-breathe {
          0%,100% { box-shadow: 0 0 0 6px rgba(16,224,160,.15), 0 0 24px rgba(16,224,160,.15); }
          50%     { box-shadow: 0 0 0 10px rgba(16,224,160,.15), 0 0 40px rgba(16,224,160,.15); }
        }
        @media (prefers-reduced-motion: reduce) { .j-breathe { animation: none; } }
      `}</style>
    </div>
  )
}
