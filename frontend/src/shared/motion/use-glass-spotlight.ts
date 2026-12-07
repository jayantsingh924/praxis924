// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useEffect } from "react"

/**
 * Feeds `--mouse-x` / `--mouse-y` to every `.glass-card` on the page so the
 * spotlight gradient in `.glass-card::before` (globals.css) can follow the cursor.
 *
 * WHY A SHARED HOOK — three surfaces had grown three different implementations of
 * this, and one of them was wrong in a visible way. The login and register pages
 * imperatively set `card.style.background = "rgba(15, 23, 42, 0.4)"` on mouse-out,
 * which is a SLATE/NAVY tint; every other glass surface in the product is
 * `rgba(24, 34, 29, 0.5)`, a green-tinted charcoal. So the auth cards sat in a
 * different colour family than the rest of the site, and because it was an inline
 * style it also beat the class it was overriding and could never be fixed in CSS.
 *
 * This hook only ever writes the two custom properties. It never touches
 * `background`, `borderColor` or `transform` — those belong to `.glass-card` and its
 * `:hover` / `:focus-within` rules, so hover, focus and reduced-motion behaviour stay
 * in one place instead of being re-implemented per page in JS.
 *
 * Listeners are per-card and `passive`, not one handler on `document`: the auth pages
 * bound a non-passive `mousemove` to `document` for a single card, which puts work on
 * the scroll-blocking path for every pointer movement anywhere on the page.
 *
 * No reduced-motion branch — this tracks a position the user is actively controlling
 * rather than introducing motion of its own, and the gradient it drives is a static
 * paint. The `.glass-card:hover` transform is what reduced motion disables, in CSS.
 */
export function useGlassSpotlight(): void {
  useEffect(() => {
    const cards = Array.from(document.querySelectorAll<HTMLElement>(".glass-card"))
    if (cards.length === 0) return

    const cleanups = cards.map((card) => {
      let frame = 0
      let pending: { x: number; y: number } | null = null

      const flush = () => {
        frame = 0
        if (!pending) return
        card.style.setProperty("--mouse-x", `${pending.x}px`)
        card.style.setProperty("--mouse-y", `${pending.y}px`)
        pending = null
      }

      const onMove = (e: PointerEvent) => {
        const r = card.getBoundingClientRect()
        pending = { x: e.clientX - r.left, y: e.clientY - r.top }
        if (!frame) frame = requestAnimationFrame(flush)
      }

      card.addEventListener("pointermove", onMove, { passive: true })
      return () => {
        card.removeEventListener("pointermove", onMove)
        if (frame) cancelAnimationFrame(frame)
      }
    })

    return () => cleanups.forEach((fn) => fn())
  }, [])
}

export default useGlassSpotlight
