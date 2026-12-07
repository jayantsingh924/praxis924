// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useRef, useState, type ElementType, type ReactNode } from "react"
import { useInView } from "./use-motion"

type RevealProps = {
  children: ReactNode
  /** Stagger, in ms. Applied via the --reveal-delay custom property. */
  delay?: number
  className?: string
  /** Render as something other than a div — e.g. `as="section"` for landmarks. */
  as?: ElementType
  id?: string
}

/**
 * Fades, lifts and un-blurs its children as they enter the viewport.
 *
 * The blur is what distinguishes this from the older `.fade-in-up` already in
 * globals.css: content resolves into focus instead of only sliding, which is what
 * reads as depth. Both are kept — `.fade-in-up` still drives the sections that
 * predate this component, and converting them all at once would be a large
 * untested diff for no visual gain.
 *
 * Reduced motion is handled entirely in CSS (`.reveal` is forced to its final
 * state), so this component needs no branch for it: the class is applied either
 * way and the media query wins.
 */
export function Reveal({ children, delay = 0, className = "", as: Tag = "div", id }: RevealProps) {
  const ref = useRef<HTMLDivElement>(null)
  const inView = useInView(ref)
  const [done, setDone] = useState(false)

  // Drop `will-change` once the transition has run. Leaving it on pins a GPU
  // layer per revealed node for the life of the page, which on a long landing
  // page is dozens of layers doing nothing.
  useEffect(() => {
    if (!inView) return
    const t = setTimeout(() => setDone(true), 700 + delay)
    return () => clearTimeout(t)
  }, [inView, delay])

  return (
    <Tag
      ref={ref}
      id={id}
      className={`reveal ${inView ? "reveal-in" : ""} ${done ? "reveal-done" : ""} ${className}`}
      style={delay ? ({ "--reveal-delay": `${delay}ms` } as React.CSSProperties) : undefined}
    >
      {children}
    </Tag>
  )
}

export default Reveal
