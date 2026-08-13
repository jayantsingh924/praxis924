// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

// Motion primitives for the landing page. Deliberately dependency-free — see the
// "Landing-page motion layer" comment in globals.css for why.

import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react"

/**
 * `useLayoutEffect` on the client, `useEffect` on the server.
 *
 * Technique taken from 21st.dev's Tabs component (ddoemonn). Needed whenever an
 * effect must run BEFORE paint — measuring an element, or hiding something that
 * SSR deliberately rendered visible. Calling `useLayoutEffect` directly logs a
 * warning during SSR because it cannot run there; calling `useEffect` instead
 * lets one frame paint first, which is exactly the flash we are avoiding.
 */
export const useIsoLayoutEffect = typeof window === "undefined" ? useEffect : useLayoutEffect

/**
 * True when the OS asks for reduced motion.
 *
 * Starts `false` and flips in an effect on purpose: `window.matchMedia` does not
 * exist during SSR, and reading it during render would either crash the server
 * build or hydration-mismatch. The CSS in globals.css is the real guarantee —
 * this hook exists only so JS-driven loops (typewriter, terminal, rAF pointer
 * tracking) can stop scheduling work that CSS has already made invisible.
 */
export function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false)

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)")
    setReduced(mq.matches)
    const onChange = (e: MediaQueryListEvent) => setReduced(e.matches)
    // addEventListener over the deprecated addListener; Safari < 14 is out of scope.
    mq.addEventListener("change", onChange)
    return () => mq.removeEventListener("change", onChange)
  }, [])

  return reduced
}

/**
 * Fires once when `ref` scrolls into view, then stops observing.
 *
 * One-shot by design: a reveal that re-hides when you scroll back up makes a long
 * page feel broken, and re-triggering costs an observer callback per scroll.
 */
export function useInView<T extends HTMLElement>(
  ref: RefObject<T | null>,
  { rootMargin = "-80px", threshold = 0.01 }: { rootMargin?: string; threshold?: number } = {},
): boolean {
  const [inView, setInView] = useState(false)

  useEffect(() => {
    const el = ref.current
    if (!el) return

    // No IntersectionObserver (very old browsers, some test envs) ⇒ show the
    // content immediately rather than leaving the page permanently blank.
    if (typeof IntersectionObserver === "undefined") {
      setInView(true)
      return
    }

    const obs = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setInView(true)
          obs.disconnect()
        }
      },
      { rootMargin, threshold },
    )
    obs.observe(el)
    return () => obs.disconnect()
  }, [ref, rootMargin, threshold])

  return inView
}

/**
 * Normalised pointer position (-0.5 … 0.5 on both axes) relative to `ref`'s box,
 * throttled to one update per animation frame.
 *
 * Returns a ref rather than state: this fires on every pointermove, and putting it
 * in state would re-render the hero on each event. Callers read `.current` inside
 * their own rAF loop and write CSS custom properties.
 */
export function usePointerRatio<T extends HTMLElement>(
  ref: RefObject<T | null>,
  enabled = true,
): RefObject<{ x: number; y: number }> {
  const ratio = useRef({ x: 0, y: 0 })

  useEffect(() => {
    const el = ref.current
    if (!el || !enabled) return

    let frame = 0
    let pending: { x: number; y: number } | null = null

    const flush = () => {
      frame = 0
      if (pending) {
        ratio.current = pending
        pending = null
      }
    }

    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect()
      if (r.width === 0 || r.height === 0) return
      pending = {
        x: (e.clientX - r.left) / r.width - 0.5,
        y: (e.clientY - r.top) / r.height - 0.5,
      }
      if (!frame) frame = requestAnimationFrame(flush)
    }

    const onLeave = () => {
      pending = { x: 0, y: 0 }
      if (!frame) frame = requestAnimationFrame(flush)
    }

    // Passive: this handler never calls preventDefault, and saying so keeps
    // pointermove off the main thread's scroll-blocking path.
    el.addEventListener("pointermove", onMove, { passive: true })
    el.addEventListener("pointerleave", onLeave, { passive: true })
    return () => {
      el.removeEventListener("pointermove", onMove)
      el.removeEventListener("pointerleave", onLeave)
      if (frame) cancelAnimationFrame(frame)
    }
  }, [ref, enabled])

  return ratio
}
