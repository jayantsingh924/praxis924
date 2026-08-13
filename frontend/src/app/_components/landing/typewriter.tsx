// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useRef, useState } from "react"
import { useReducedMotion } from "../../../components/motion/use-motion"

type TypewriterProps = {
  /** Rotating phrases. The FIRST one is what crawlers and no-JS visitors read. */
  phrases: readonly string[]
  className?: string
  /**
   * Static text rendered immediately before the rotating part, on the same line.
   *
   * It lives INSIDE this component rather than beside it so the measuring ghosts
   * include its width. Placed outside — as a sibling in a centred flex row — the
   * row's width would change when the ghosts mount and the prefix would visibly
   * slide sideways. Here the grid cell already accounts for it, so nothing moves.
   */
  prefix?: string
  /** Styling for `prefix` only, so it can differ from the rotating text. */
  prefixClassName?: string
  typeMs?: number
  deleteMs?: number
  holdMs?: number
}

/**
 * Types and deletes a rotating list of phrases.
 *
 * ⚠️ SEO: the initial render is `phrases[0]` IN FULL, not an empty string.
 *
 * This is the whole reason the component is shaped this way. The typewriter sits
 * inside the page's `<h1>` — the single strongest on-page ranking signal — and a
 * crawler that doesn't execute JS reads whatever is in the server HTML. Starting
 * empty (or mid-word, as a naive implementation does) would ship an `<h1>` reading
 * "Learn with an AI mentor that" and would also cause a visible hydration flash.
 * Rendering the complete first phrase means the HTML is always a whole sentence;
 * the animation is pure enhancement layered on after mount.
 *
 * The same reasoning covers `prefers-reduced-motion`: it renders the full first
 * phrase and never schedules a timer.
 */
export function Typewriter({
  phrases,
  className = "",
  prefix = "",
  prefixClassName = "",
  typeMs = 55,
  deleteMs = 28,
  holdMs = 1900,
}: TypewriterProps) {
  const first = phrases[0] ?? ""
  const [text, setText] = useState(first)
  const [animating, setAnimating] = useState(false)
  const reduced = useReducedMotion()

  // Latest-value refs so the single timer chain never closes over stale state.
  const phraseIdx = useRef(0)
  const charIdx = useRef(first.length)
  const deleting = useRef(false)

  useEffect(() => {
    if (reduced || phrases.length === 0) return
    // A single phrase has nothing to rotate to — typing it once then stopping is
    // just a flicker, so leave the static text alone.
    if (phrases.length === 1) return

    setAnimating(true)
    let timer: ReturnType<typeof setTimeout>
    let cancelled = false

    const tick = () => {
      if (cancelled) return
      const current = phrases[phraseIdx.current]

      if (!deleting.current) {
        if (charIdx.current < current.length) {
          charIdx.current += 1
          setText(current.slice(0, charIdx.current))
          timer = setTimeout(tick, typeMs)
        } else {
          deleting.current = true
          timer = setTimeout(tick, holdMs)
        }
      } else {
        if (charIdx.current > 0) {
          charIdx.current -= 1
          setText(current.slice(0, charIdx.current))
          timer = setTimeout(tick, deleteMs)
        } else {
          deleting.current = false
          phraseIdx.current = (phraseIdx.current + 1) % phrases.length
          timer = setTimeout(tick, typeMs)
        }
      }
    }

    // Hold the server-rendered phrase briefly before the first deletion, so the
    // first thing a visitor sees is the complete sentence they can actually read.
    deleting.current = true
    timer = setTimeout(tick, holdMs)

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [phrases, typeMs, deleteMs, holdMs, reduced])

  return (
    /*
     * ZERO LAYOUT SHIFT, and not by guessing a min-height.
     *
     * The phrases wrap to different numbers of lines — one line on a wide screen,
     * two or three on a phone — so the heading's height changes as they rotate, and
     * everything below it (CTAs, terminal) slides down and back up on every cycle.
     * A hand-tuned `min-h` only papers over it: it breaks the moment a phrase, a
     * font size, or a viewport width changes.
     *
     * Instead every phrase is rendered into the SAME grid cell, with the inactive
     * ones `invisible`. The grid sizes itself to the tallest one, so the box is
     * exactly as tall as the worst case at whatever the current width happens to be
     * — measured by the browser, not estimated by us. Nothing ever moves.
     *
     * The measuring ghosts are gated on `animating`, i.e. they only exist AFTER
     * mount. That is not an optimisation, it protects the `<h1>`: their text is real
     * text content, so rendering them server-side would put all four phrases into
     * the heading and ship a keyword-stuffed `<h1>` to crawlers. Gating them is
     * safe because the shift they prevent can only happen once the animation runs,
     * and the animation needs JS anyway — no JS means no rotation, so no shift.
     */
    <span className="grid">
      {animating &&
        phrases.map((p) => (
          <span
            key={p}
            aria-hidden
            className="invisible col-start-1 row-start-1 pointer-events-none select-none"
          >
            {/* `prefix` is measured too — otherwise the cell is sized for the
                rotating text alone and the visible line overflows it. */}
            {prefix}
            {p}
          </span>
        ))}
      <span className="col-start-1 row-start-1">
        {prefix && <span className={prefixClassName}>{prefix}</span>}
        <span className={className}>
          {text}
          {/* aria-hidden: a blinking bar is decoration. Without this, screen readers
              announce the caret as stray content inside the heading. Nested inside the
              rotating span so it inherits that colour, not the prefix's. */}
          {animating && <span className="type-caret" aria-hidden />}
        </span>
      </span>
    </span>
  )
}

export default Typewriter
