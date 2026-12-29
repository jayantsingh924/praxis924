// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import { useMemo } from "react"

/**
 * Drifting ambient motes. Used behind the landing hero and, at a lower `count`,
 * behind the page headers of the rest of the public site — the shared texture is
 * a large part of what makes those pages read as the same product.
 *
 * ⚠️ Positions are DERIVED FROM THE INDEX, never `Math.random()`.
 *
 * This component renders during SSR, so a random position would differ between the
 * server HTML and the client's first render — a guaranteed hydration mismatch
 * (React #418), which in this codebase is a known recurring class of bug (see the
 * auth-store note in CLAUDE.md). A cheap hash of the index gives the same
 * scattered-looking result while being identical on both sides.
 *
 * The animation itself is CSS (`.animate-particle`) and is disabled outright under
 * `prefers-reduced-motion` — drifting specks are exactly the kind of ambient motion
 * that triggers vestibular discomfort.
 */

/** Deterministic pseudo-random in [0,1] from two integers. Rounded because Math.sin is not
 * bit-identical across JS engines: Node and Chrome differ in the 11th digit, so the
 * server and client would otherwise render slightly different style values. */
function hash(i: number, salt: number): number {
  const x = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
  return Math.round((x - Math.floor(x)) * 1e4) / 1e4
}

export function ParticleField({ count = 26 }: { count?: number } = {}) {
  const particles = useMemo(
    () =>
      Array.from({ length: count }, (_, i) => ({
        left: hash(i, 1) * 100,
        bottom: hash(i, 2) * 60,
        size: 1.5 + hash(i, 3) * 2.5,
        delay: hash(i, 4) * 14,
        duration: 11 + hash(i, 5) * 9,
        drift: (hash(i, 6) - 0.5) * 120,
        peak: 0.25 + hash(i, 7) * 0.4,
      })),
    [count],
  )

  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none" aria-hidden>
      {particles.map((p, i) => (
        <span
          key={i}
          className="animate-particle absolute rounded-full bg-primary"
          style={
            {
              left: `${p.left}%`,
              bottom: `${p.bottom}%`,
              width: `${p.size}px`,
              height: `${p.size}px`,
              "--particle-delay": `${p.delay}s`,
              "--particle-dur": `${p.duration}s`,
              "--drift": `${p.drift}px`,
              "--particle-peak": p.peak,
            } as React.CSSProperties
          }
        />
      ))}
    </div>
  )
}

export default ParticleField
