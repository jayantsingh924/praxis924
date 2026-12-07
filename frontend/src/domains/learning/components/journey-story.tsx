// Praxis924 — The Journey: one spine, the learner's story (J1/J2). © 2026 Jayant Singh. Licensed under the MIT License; see LICENSE.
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
 * - Never "Week N", never backend nouns, never a completion state — the page
 *   closes with "The journey continues…".
 *
 * ADR 0031 Amendment 2 (v2) — this page is EDITORIAL, not exhaustive. v1 rendered
 * the whole track above the hero and became a curriculum browser: the exact thing
 * ADR 0031 already forbade, in those words. The philosophy was never missing, it was
 * unenforceable — so the caps below are code, and `journey-laws.spec.ts` fails the
 * build if they drift. A projection endpoint says what EXISTS; this surface decides
 * what deserves the learner's eye. Rendering a payload one-to-one is not a design.
 */
import { useLayoutEffect, useRef, useState } from "react"
import Link from "next/link"
import { LearnerState } from "../api/learner-service"
import { Mission } from "@/domains/mentor/api/mentor-service"
import { STORY } from "@/domains/mentor/lib/lucy-voice"
import { splitJourney, type JourneyStop } from "../lib/journey-editorial"

type Stop = JourneyStop

/** CL-5 — a STRAIGHT spine. The curve was never a taste problem: stretched across a
 *  whole track it read as "SVG path", not "journey". A straight line needs no bezier,
 *  no per-dot measurement and no ResizeObserver — only the chapter dot's offset, so
 *  the travelled part can stop exactly there. Every dot is centred on one x
 *  (`--rail`), because a spine whose dots are not collinear cannot be straight. */
function useSpineTop(chapterDot: React.RefObject<HTMLElement | null>, deps: unknown[]) {
  const [y, setY] = useState(0)
  useLayoutEffect(() => {
    const el = chapterDot.current
    const host = el?.offsetParent as HTMLElement | null
    if (!el || !host) return
    const measure = () =>
      setY(el.getBoundingClientRect().top - host.getBoundingClientRect().top + el.offsetHeight / 2)
    measure()
    const ro = new ResizeObserver(measure)
    ro.observe(host)
    return () => ro.disconnect()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return y
}

export function JourneyStory({ lstate, mission }: { lstate: LearnerState; mission: Mission | null }) {
  const wrap = useRef<HTMLDivElement>(null)
  const chapterRef = useRef<HTMLElement>(null)
  const chapterDotRef = useRef<HTMLSpanElement>(null)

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

  const spineTop = useSpineTop(chapterDotRef, [past.length, future.length, current?.path, items.length])

  // CL-2 — the chapter is visible WITHOUT scrolling, so the page no longer scrolls
  // to it. v1's scroll memory existed only because the chapter sat below a whole
  // curriculum; with the past capped at two it is near the top, and auto-scrolling
  // would now hide the very history that gives the chapter its meaning.

  // CL-6 — a Journey without a current chapter is an invalid state, not an empty
  // one. Unreachable by construction (the index falls back to the last stop), so
  // this is a guard that must stay loud: silently rendering nothing is how a broken
  // learner model reaches production looking like an empty page.
  if (stops.length > 0 && !current) {
    throw new Error("JourneyStory: stops present but no current chapter — invalid journey state (ADR 0031 Am.2 CL-6)")
  }
  if (!current) return null

  return (
    <div ref={wrap}
         className="relative [--pad:36px] sm:[--pad:64px] [--rail:14px] sm:[--rail:22px]
                    [--dotx:calc(var(--rail)-var(--pad))] pl-[var(--pad)] max-w-[820px] mx-auto pb-4">
      {/* CL-5 — the spine: one straight line, travelled part lit up to the chapter. */}
      <span aria-hidden className="pointer-events-none absolute top-0 bottom-0 w-px -translate-x-1/2 bg-hairline
                                  [mask-image:linear-gradient(to_bottom,black_80%,transparent_100%)]" style={{ left: "var(--rail)" }} />
      {spineTop > 0 && (
        <span aria-hidden className="pointer-events-none absolute top-0 w-px -translate-x-1/2 bg-gradient-to-b from-progress-done to-primary"
              style={{ left: "var(--rail)", height: spineTop }} />
      )}

      {/* ── the settled past — CL-1: every stop here is FINISHED ────── */}
      {past.map((p) => (
        <div key={p.path} data-journey-stop="past" className="relative pb-8">
          <span className="absolute top-[5px] w-[14px] h-[14px] -translate-x-1/2 rounded-full bg-progress-done
                           flex items-center justify-center text-[8px] text-on-progress-done"
                style={{ left: "var(--dotx)" }}>✓</span>
          <p className="font-narrative text-[17px] font-normal text-on-surface-variant m-0">{p.name}</p>
          {/* CL-3: identity, never a count. "0 of 6" is Library language and is
              emotionally dead here — the identity line exists to replace it. */}
          {p.identity && <p className="font-narrative text-[14px] text-on-surface-variant/60 mt-1">{p.identity}</p>}
        </div>
      ))}

      {/* ── THE CHAPTER — hero and current node are one thing ───────── */}
      <section ref={chapterRef} data-journey-chapter className="relative mt-7 pb-16">
        <span ref={chapterDotRef}
              className="absolute top-[10px] sm:top-[16px] w-[18px] h-[18px] sm:w-[22px] sm:h-[22px] -translate-x-1/2 rounded-full bg-primary j-breathe
                         ring-4 ring-surface shadow-[0_0_0_1px_rgba(16,224,160,.35)]"
              style={{ left: "var(--dotx)" }} />
        {/* The chapter is not beside the spine, it grows out of it. */}
        <span aria-hidden className="absolute top-[18px] sm:top-[26px] w-[14px] sm:w-[24px] h-[2px] rounded-full
                                     bg-gradient-to-r from-primary to-transparent"
              style={{ left: "calc(var(--dotx) + 11px)", width: "calc(var(--pad) - var(--rail) - 20px)" }} />
        <h1 className="font-narrative text-[clamp(28px,5.6vw,38px)] font-normal leading-[1.16] tracking-[-0.015em] text-on-surface m-0 text-balance">
          {current.name}.
        </h1>
        {STORY.crossed(prevName) && (
          <p className="font-narrative text-[clamp(16px,3.4vw,19px)] text-on-surface-variant leading-relaxed mt-3 max-w-[42ch] text-balance">
            {STORY.crossed(prevName)}
          </p>
        )}
        {current.identity && (
          <p className="font-narrative text-[15px] text-on-surface-variant/80 mt-2">{current.identity}</p>
        )}
        {first && STORY.observation(first.title) && (
          <p className="font-narrative text-[18px] text-on-surface mt-6 max-w-[40ch]
                        before:content-[''] before:block before:w-9 before:h-px before:bg-primary before:mb-4">
            {STORY.observation(first.title)}
          </p>
        )}
        <Link href={continueHref}
              className="inline-flex items-center gap-2 mt-6 text-primary font-semibold text-[15px]
                         border-b border-primary/40 pb-0.5 hover:border-primary transition-colors w-max">
          {STORY.continueCta}
        </Link>

        {items.length > 0 && (
          <div className="mt-8 pl-5 border-l border-outline-variant/25">
            {/* CL-3 — the count that used to sit here ("3 / 9") was the last piece
                of Library language on the page. Progress numbers have one home. */}
            <p className="text-[10px] tracking-[0.22em] uppercase text-on-surface-variant/70 mb-3">
              {STORY.todayLabel}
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
      {future.map((f, i) => {
        // A CONTENT GAP (a required stop with no lesson tagged to it yet, `total === 0`)
        // rendered identically to a teachable stop reads as a promise Praxis cannot yet
        // keep — the learner can't tell "coming up next" from "we don't have this yet".
        // Found 2026-08-27: an enterprise JD's uncovered competencies (e.g. AWS Bedrock)
        // sat in this exact list, visually indistinguishable from stops with real lessons.
        const isContentGap = f.total === 0
        return (
          <div key={f.path} data-journey-stop="future"
               className={`relative pb-10 ${i === 0 ? "" : i === 1 ? "opacity-80" : "opacity-65"}`}>
            <span className={`absolute top-[7px] w-[9px] h-[9px] -translate-x-1/2 rounded-full border bg-surface ${isContentGap ? "border-on-surface-variant/25 border-dashed" : "border-on-surface-variant/50"}`}
                  style={{ left: "var(--dotx)" }} />
            <p className="font-narrative text-[19px] font-normal text-on-surface/85 m-0 tracking-[-0.005em]">{f.name}</p>
            {isContentGap ? (
              <p className="font-narrative text-[13.5px] text-on-surface-variant/55 mt-1.5 italic">
                Praxis is still building this — not teachable yet.
              </p>
            ) : (
              f.identity_future && <p className="font-narrative text-[14.5px] text-on-surface-variant/75 mt-1.5">{f.identity_future}</p>
            )}
          </div>
        )
      })}

      {/* the road does not end — the last stop is unnamed, and that is the point */}
      <div className="relative mt-10">
        <span className="absolute top-[8px] w-[5px] h-[5px] -translate-x-1/2 rounded-full bg-on-surface-variant/25"
              style={{ left: "var(--dotx)" }} />
        <p className="font-narrative text-sm text-on-surface-variant/45 tracking-wide pb-16 sm:pb-0">{STORY.ending}</p>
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
