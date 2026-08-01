/*
 * Praxis924 — Lucy's canonical visual identity.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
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
 *   ≤ 32px  → her FACE (components/lucy-face.tsx) — a 20KB crop of the pack, for chips,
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
 * NO NEW ARTWORK, NO ANIMATIONS. These eleven expressions are the complete vocabulary.
 * If a surface seems to need a twelfth, the surface is wrong.
 */
"use client"

import Image from "next/image"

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

  // The pack is portrait; height is the meaningful dimension, width follows the art.
  // `width` is required by next/image, so it is derived from the pack's ~0.66 ratio and
  // then overridden in CSS to keep the real aspect.
  return (
    <Image
      src={`/lucy/${expression}.webp`}
      alt="Lucy"
      height={px}
      width={Math.round(px * 0.7)}
      priority={priority}
      className={className}
      style={{ height: px, width: "auto" }}
    />
  )
}
