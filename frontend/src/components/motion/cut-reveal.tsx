// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useMemo, useRef, useState, type ElementType } from "react"
import { useInView, useIsoLayoutEffect } from "./use-motion"

/**
 * Text that rises into view word by word, each word clipped to its own box.
 *
 * PORTED from 21st.dev's "Vertical Cut Reveal" by cnippet.dev (component id 18595).
 * What was kept is the mechanism; what was dropped is its runtime:
 *
 *  • KEPT — each word in an `overflow: hidden` wrapper with its inner span rising
 *    from below. The listing describes this as a "clip-path wipe", but the source
 *    does not use clip-path, and the difference matters: a transform composites,
 *    while animating `clip-path` repaints the text every frame.
 *  • KEPT — the `sr-only` full-text copy with every animated span `aria-hidden`.
 *    Without it, assistive tech reads a headline one word per element, and this
 *    component is used on the `<h1>`, so the real text must stay in the DOM
 *    intact for crawlers too.
 *  • DROPPED — `motion/react` springs, replaced by a cubic-bezier keyframe
 *    (`.cut-reveal-el` in globals.css). A spring needs a JS animation runtime;
 *    this page deliberately ships none (owner ruling — see the motion layer note
 *    in globals.css).
 *  • DROPPED — `staggerFrom: "random"`, which the original computes with
 *    `Math.random()`. This renders during SSR, so a random delay differs between
 *    the server HTML and the client's first paint — a hydration mismatch (React
 *    #418), a known recurring bug class here. Only deterministic orders survive.
 *  • DROPPED — per-character splitting and its `Intl.Segmenter` grapheme
 *    handling. Word-level is what a display headline wants, and character-level
 *    on a 30-character headline is 30 animated nodes for no visible gain.
 *
 * Fires when scrolled into view rather than on mount, so a headline below the
 * fold still performs its entrance when it is actually seen.
 */

type CutRevealProps = {
  /** Plain text. Split on spaces, so markup is not supported by design. */
  text: string
  /** Per-word stagger in ms. */
  stagger?: number
  /** Delay before the first word, in ms. */
  delay?: number
  /** `first` reads left-to-right; `center` opens outward from the middle. */
  from?: "first" | "center"
  className?: string
  as?: ElementType
}

export function CutReveal({
  text,
  stagger = 70,
  delay = 0,
  from = "first",
  className = "",
  as: Tag = "span",
}: CutRevealProps) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { rootMargin: "-40px" })

  // ⚠️ NO-JS SAFETY. The server renders the words UNPARKED (no transform), so a
  // visitor without JS — or one whose bundle fails — still sees the headline.
  // Only once we know JS is running do we hide them to animate. This is used on
  // the `<h1>`, so shipping SSR HTML with the headline translated out of its own
  // clip box would mean the single most important element on the site renders
  // blank whenever JS does not execute.
  //
  // Isomorphic LAYOUT effect, not `useEffect`: it must land before paint, or the
  // words flash visible and then drop down to rise again.
  const [armed, setArmed] = useState(false)
  useIsoLayoutEffect(() => {
    setArmed(true)
  }, [])

  const words = useMemo(() => text.split(" "), [text])

  const delayFor = (i: number) => {
    const step = from === "center" ? Math.abs(Math.floor(words.length / 2) - i) : i
    return delay + step * stagger
  }

  return (
    <Tag ref={ref} className={`inline-flex flex-wrap whitespace-pre-wrap ${className}`}>
      {/* The real text, for screen readers and crawlers. The visible spans below
          are decorative duplicates. */}
      <span className="sr-only">{text}</span>

      {words.map((word, i) => (
        <span
          key={`${word}-${i}`}
          aria-hidden
          // overflow-hidden is the "cut": the inner span starts below this box.
          // `pb-[0.12em]` gives descenders room so a `g` is not shaved off — the
          // clip edge sits on the text box, not the visual baseline.
          className="inline-flex overflow-hidden pb-[0.12em]"
        >
          <span
            className={armed && inView ? "cut-reveal-el" : "inline-block"}
            style={
              armed && inView
                ? ({ "--cut-delay": `${delayFor(i)}ms` } as React.CSSProperties)
                : armed
                  ? // JS is running but this has not scrolled into view yet —
                    // park it below the clip, ready to rise.
                    { transform: "translateY(110%)" }
                  : // Server render / pre-hydration: visible, unparked.
                    undefined
            }
          >
            {word}
            {i < words.length - 1 ? " " : ""}
          </span>
        </span>
      ))}
    </Tag>
  )
}

export default CutReveal
