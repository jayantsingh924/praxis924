/*
 * Praxis924 — Lucy's canonical visual identity.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 *   LUCY IS AN APPLICATION-LEVEL DESIGN SYSTEM ASSET, NOT A FEATURE ASSET.
 *
 * She is not Chat's property, not the Dashboard's, not Mentor OS's. She is the identity
 * of the whole application. Any surface that represents her goes through this component,
 * so there is exactly ONE place that decides what she looks like — the failure this
 * replaces is the sparkle icon that introduced her on the onboarding screen while the
 * real character sat unconnected in a corner.
 *
 * TWO RENDER PATHS, one component:
 *   ≤ 32px  → her FACE (domains/mentor/components/lucy-face.tsx) — a 20KB crop of the pack, for chips,
 *             status lines, buttons and avatars. This used to be a separate hand-drawn
 *             vector mark; two drawings of one character disagreed on every screen that
 *             showed both, so the small path now shows the same art as the large one.
 *   > 32px  → the illustrated expression pack (public/lucy/*.webp), which is the
 *             canonical artwork everywhere she is actually PRESENT rather than merely
 *             labelled.
 *
 * The pack shipped as 922×1152 PNGs with a transparency checkerboard baked in as real
 * pixels (RGB, no alpha) totalling 13MB. They were keyed, trimmed and converted to WebP
 * — 517KB for all eleven. Do not re-add the originals to the app; they are source art.
 *
 * NO NEW ARTWORK. These eleven expressions are the complete vocabulary.
 * If a surface seems to need a twelfth, the surface is wrong.
 *
 * Pass 4 (Sprint 1): stance changes crossfade 400ms — never abrupt image cuts. Humans
 * do not snap between mentor states; Lucy must not either. Reduced-motion → instant.
 */
"use client"

import Image from "next/image"
import { useEffect, useRef, useState } from "react"

import { LucyFace, LUCY_FACE_SIZES } from "./lucy-face"

/** The complete expression vocabulary. Filenames in public/lucy/ match these exactly. */
export type LucyExpressionName =
  | "neutral"
  | "welcome"
  | "teaching"
  | "thinking"
  | "listening"
  | "encouraging"
  | "celebration"
  | "concern"
  | "curious"
  | "focus"
  | "success"

/** Named sizes, so surfaces cite a role rather than inventing pixel values. */
export const LUCY_SIZES = {
  /** Inline with text: chips, badges, breadcrumbs. Vector. */
  xs: 20,
  /** Navigation entries, small headers. Vector. */
  sm: 28,
  /** Accompanying — lesson rails, inline reactions, list rows. */
  md: 96,
  /** Speaking — review verdicts, empty states, onboarding beats. */
  lg: 180,
  /** Hosting — she owns the screen (dashboard opening). */
  xl: 280,
} as const

export type LucySize = keyof typeof LUCY_SIZES

/** Above this, the illustrated pack; at or below it, the vector mark. */
const VECTOR_MAX = 32

/** Pass 4 stance transition — inside the 0.3–0.5s owner window. */
const STANCE_CROSSFADE_MS = 400

export function LucyExpression({
  expression = "neutral",
  size = "md",
  className = "",
  priority = false,
}: {
  expression?: LucyExpressionName
  /** A named role, or an explicit pixel height when a layout genuinely needs one. */
  size?: LucySize | number
  className?: string
  /** Set on the dashboard host only — she is the largest thing above the fold there. */
  priority?: boolean
}) {
  const px = typeof size === "number" ? size : LUCY_SIZES[size]

  if (px <= VECTOR_MAX) {
    // The 20px floor in lucy-face.tsx is a legibility limit, not a preference — below
    // it her brow points vanish and she reads as a smudge. Enforce it here rather than
    // trusting every caller to have read that comment. (Review, 2026-08-01.)
    return (
      <LucyFace
        size={Math.max(px, LUCY_FACE_SIZES.xs)}
        className={className}
        priority={priority}
      />
    )
  }

  return (
    <LucyStanceFigure
      expression={expression}
      px={px}
      className={className}
      priority={priority}
    />
  )
}

/**
 * Crossfades between pack poses. Remounting `<Image key={expression}>` caused abrupt
 * cuts — Pass 4 forbids that. Previous pose fades out while the next fades in; the box
 * holds the wider of the two ratios so the layout does not jump mid-transition.
 */
function LucyStanceFigure({
  expression,
  px,
  className,
  priority,
}: {
  expression: LucyExpressionName
  px: number
  className: string
  priority: boolean
}) {
  const shownRef = useRef(expression)
  const [curr, setCurr] = useState(expression)
  const [prev, setPrev] = useState<LucyExpressionName | null>(null)
  const [currOpaque, setCurrOpaque] = useState(true)
  const [prevOpaque, setPrevOpaque] = useState(false)

  useEffect(() => {
    if (expression === shownRef.current) return

    const from = shownRef.current
    shownRef.current = expression

    const reduce =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    if (reduce) {
      setPrev(null)
      setPrevOpaque(false)
      setCurr(expression)
      setCurrOpaque(true)
      return
    }

    // Outgoing starts visible; incoming starts invisible — then swap over 400ms.
    setPrev(from)
    setPrevOpaque(true)
    setCurr(expression)
    setCurrOpaque(false)

    let cancelled = false
    let raf2 = 0
    const raf1 = requestAnimationFrame(() => {
      raf2 = requestAnimationFrame(() => {
        if (cancelled) return
        setCurrOpaque(true)
        setPrevOpaque(false)
      })
    })
    const t = window.setTimeout(() => {
      if (!cancelled) {
        setPrev(null)
        setPrevOpaque(false)
      }
    }, STANCE_CROSSFADE_MS)

    return () => {
      cancelled = true
      cancelAnimationFrame(raf1)
      cancelAnimationFrame(raf2)
      window.clearTimeout(t)
    }
  }, [expression])

  const w = (name: LucyExpressionName) => Math.round(px * LUCY_RATIOS[name])
  const boxW = prev ? Math.max(w(curr), w(prev)) : w(curr)

  return (
    <div
      className={`relative inline-block overflow-hidden ${className}`}
      style={{ height: px, width: boxW }}
      data-lucy-stance={curr}
    >
      {prev && (
        <Image
          src={`/lucy/${prev}.webp`}
          alt=""
          height={px}
          width={w(prev)}
          aria-hidden
          className={`pointer-events-none absolute left-1/2 top-0 h-full w-auto max-w-none -translate-x-1/2 object-contain transition-opacity ease-out ${
            prevOpaque ? "opacity-100" : "opacity-0"
          }`}
          style={{
            height: px,
            transitionDuration: `${STANCE_CROSSFADE_MS}ms`,
          }}
        />
      )}
      <Image
        src={`/lucy/${curr}.webp`}
        alt="Lucy"
        height={px}
        width={w(curr)}
        priority={priority}
        className={`pointer-events-none h-full w-auto max-w-none object-contain transition-opacity ease-out ${
          prev ? "absolute left-1/2 top-0 -translate-x-1/2" : "relative mx-auto block"
        } ${currOpaque ? "opacity-100" : "opacity-0"}`}
        style={{
          height: px,
          transitionDuration: `${STANCE_CROSSFADE_MS}ms`,
        }}
      />
    </div>
  )
}

/**
 * True width ÷ height of each pose, measured off the shipped webps — NOT estimated.
 *
 * This replaced a single hardcoded `0.7`, which was wrong for eight of the eleven poses:
 * the pack actually spans 0.623 (curious) to 0.793 (teaching), because the poses differ —
 * welcome and celebration raise her paws, teaching turns her body. The same fact is why
 * `scripts/make-lucy-face.mjs` refuses to CSS-crop the pack at render time.
 *
 * It was not a cosmetic mismatch. `width`/`height` on next/image is what the browser
 * reserves BEFORE the art loads, so a wrong ratio books the wrong box and the layout
 * shifts when the real image arrives — `teaching` was reserved 13% too narrow. Chrome
 * surfaces it as "Image with src … has either width or height modified, but not the
 * other", which is easy to dismiss as noise; it is a CLS warning.
 *
 * Regenerate after any redraw of the pack:
 *   node -e "const s=require('sharp'),f=require('fs');(async()=>{for(const n of f.readdirSync('public/lucy').filter(x=>x.endsWith('.webp')&&x!=='face.webp').sort()){const m=await s('public/lucy/'+n).metadata();console.log(n,(m.width/m.height).toFixed(3))}})()"
 */
const LUCY_RATIOS: Record<LucyExpressionName, number> = {
  neutral: 0.636,
  welcome: 0.634,
  teaching: 0.793,
  thinking: 0.678,
  listening: 0.736,
  encouraging: 0.676,
  celebration: 0.768,
  concern: 0.646,
  curious: 0.623,
  focus: 0.725,
  success: 0.661,
}
