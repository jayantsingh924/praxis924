// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect, useRef } from "react"

/**
 * A 2px mint bar pinned to the very top of the viewport, showing read position.
 *
 * Fixed to the viewport rather than parented to the header: the header is a floating
 * rounded pill, and a full-width bar inside it would either get clipped by the
 * border radius or have to inherit it and stop looking like a progress track.
 *
 * Writes a CSS custom property instead of setting React state: scroll fires far
 * more often than 60fps on a trackpad, and re-rendering the header on each event
 * would make the whole nav — logo, links, auth buttons — reconcile while scrolling.
 * The transform lives in `.scroll-progress` in globals.css.
 *
 * No reduced-motion branch is needed: this reflects a position the user is already
 * changing themselves rather than introducing motion of its own, and the CSS
 * removes its easing under the media query so it tracks exactly.
 */
export function ScrollProgress() {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return

    let frame = 0

    const update = () => {
      frame = 0
      const doc = document.documentElement
      // Guard the divide: a page shorter than the viewport has zero scrollable
      // distance, and 0/0 would write `NaN` into the transform.
      const scrollable = doc.scrollHeight - doc.clientHeight
      const ratio = scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0
      el.style.setProperty("--scroll-progress", ratio.toFixed(4))
    }

    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update)
    }

    update()
    window.addEventListener("scroll", onScroll, { passive: true })
    window.addEventListener("resize", onScroll, { passive: true })
    return () => {
      window.removeEventListener("scroll", onScroll)
      window.removeEventListener("resize", onScroll)
      if (frame) cancelAnimationFrame(frame)
    }
  }, [])

  return (
    <div
      ref={ref}
      className="scroll-progress fixed top-0 left-0 z-[60] h-[2px] w-full bg-gradient-to-r from-primary via-secondary to-primary"
      aria-hidden
    />
  )
}

export default ScrollProgress
