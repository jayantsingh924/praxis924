// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useRef, useState, type ReactNode } from "react"
import { useReducedMotion } from "./use-motion"

type TiltPanelProps = {
  children: ReactNode
  /** Maximum rotation in degrees on each axis. */
  max?: number
  className?: string
  /** Set false to skip the pointer-following sheen (e.g. on a busy code panel). */
  glare?: boolean
}

/**
 * A card that tilts toward the pointer, with a sheen that tracks it.
 *
 * The transform lives in CSS (`.tilt-panel` in globals.css); this component only
 * writes two custom properties per animation frame. That keeps the pointer handler
 * off the layout path entirely — it never reads or writes geometry beyond one
 * cached `getBoundingClientRect`.
 *
 * Coarse pointers get nothing: a tilt that responds to touch fires on every tap and
 * makes the card feel like it wobbles when you're trying to scroll past it. The
 * check is on `(hover: hover) and (pointer: fine)` rather than a width breakpoint,
 * because a touchscreen laptop is wide and still wrong for this.
 */
export function TiltPanel({ children, max = 7, className = "", glare = true }: TiltPanelProps) {
  const ref = useRef<HTMLDivElement>(null)
  const [active, setActive] = useState(false)
  const reduced = useReducedMotion()
  const [finePointer, setFinePointer] = useState(false)

  useEffect(() => {
    const mq = window.matchMedia("(hover: hover) and (pointer: fine)")
    setFinePointer(mq.matches)
    const onChange = (e: MediaQueryListEvent) => setFinePointer(e.matches)
    mq.addEventListener("change", onChange)
    return () => mq.removeEventListener("change", onChange)
  }, [])

  useEffect(() => {
    const el = ref.current
    if (!el || reduced || !finePointer) return

    let frame = 0
    let pending: { px: number; py: number } | null = null

    const flush = () => {
      frame = 0
      if (!pending) return
      const { px, py } = pending
      pending = null
      // Invert Y→rotateX so the card leans *away* from the cursor at the top edge,
      // which is what reads as "tipping toward you" rather than sliding.
      el.style.setProperty("--tilt-x", `${(-py * 2 * max).toFixed(2)}deg`)
      el.style.setProperty("--tilt-y", `${(px * 2 * max).toFixed(2)}deg`)
      el.style.setProperty("--glare-x", `${((px + 0.5) * 100).toFixed(1)}%`)
      el.style.setProperty("--glare-y", `${((py + 0.5) * 100).toFixed(1)}%`)
    }

    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect()
      if (r.width === 0 || r.height === 0) return
      pending = {
        px: (e.clientX - r.left) / r.width - 0.5,
        py: (e.clientY - r.top) / r.height - 0.5,
      }
      if (!frame) frame = requestAnimationFrame(flush)
    }

    const onEnter = () => setActive(true)
    const onLeave = () => {
      setActive(false)
      if (frame) {
        cancelAnimationFrame(frame)
        frame = 0
      }
      pending = null
      // Reset to neutral and let the slower non-active transition ease it back.
      el.style.setProperty("--tilt-x", "0deg")
      el.style.setProperty("--tilt-y", "0deg")
    }

    el.addEventListener("pointerenter", onEnter, { passive: true })
    el.addEventListener("pointermove", onMove, { passive: true })
    el.addEventListener("pointerleave", onLeave, { passive: true })
    return () => {
      el.removeEventListener("pointerenter", onEnter)
      el.removeEventListener("pointermove", onMove)
      el.removeEventListener("pointerleave", onLeave)
      if (frame) cancelAnimationFrame(frame)
    }
  }, [max, reduced, finePointer])

  return (
    <div
      ref={ref}
      className={`tilt-panel relative ${active ? "tilt-active" : ""} ${className}`}
    >
      {children}
      {glare && <span className="tilt-glare" aria-hidden />}
    </div>
  )
}

export default TiltPanel
