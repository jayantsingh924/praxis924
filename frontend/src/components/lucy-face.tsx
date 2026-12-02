/*
 * Praxis924 — Lucy's face: the ONE way she is identified at icon size.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Owner ruling (2026-08-01): Lucy's FACE is her canonical identity across the product.
 * Wherever she is the subject — an Ask Lucy action, Mentor Notes, a line she speaks, her
 * avatar in chat — the learner should recognise her by the same face. Every one of those
 * surfaces consumes this component, so a future mascot change is one file and one asset.
 *
 * This replaced the hand-drawn vector mark (the deleted components/lucy-mark.tsx). That
 * mark was a second, lower-fidelity drawing of the same character, and having two meant
 * they disagreed: the illustrated Lucy in the hero and a flat geometric dog in the same
 * screen's buttons read as two mascots, which is the exact duplicate-representation failure
 * the mark itself was introduced to fix. The corner body register (lucy-body.tsx) was the
 * last holdout and now consumes this too, so there is exactly ONE drawing of Lucy left in
 * the product — this asset, at every size.
 *
 * WHAT THIS IS NOT:
 *   - AMENDED 2026-08-02 (screen rules §5): the floating launcher WAS excluded here — "that
 *     button means 'open a conversation', not 'Lucy', so it keeps a neutral MessageSquare."
 *     That exception is withdrawn. The button's meaning changed: it is now Lucy's Mentor
 *     Presence Entry Point, so her face belongs on it. The original worry (a face on a
 *     generic action reads as a support-bot avatar) is real and is held off by CONDITIONS,
 *     not by the artwork: she must greet with an earned observation from `greeting_seed`,
 *     and that greeting must be a moment rather than permanent furniture. If those lapse,
 *     so does the amendment, and this reverts to MessageSquare. See docs/product/
 *     lucy-screen-rules.md §5 before changing the launcher's glyph in either direction.
 *   - not for surfaces where she is PRESENT rather than labelled. Above ~40px, use
 *     <LucyExpression>, which renders the full figure and can carry an expression.
 *
 * ONE FACE PER BLOCK. She appears once at the top of a block she owns. A second face inside
 * the same block — an "Ask Lucy about this" link sitting directly under a line she just
 * spoke — is repetition, not identity; that link drops to text and an arrow. The quiz
 * explanation stacking two mascots three lines apart is what prompted this rule.
 */
"use client"

import Image from "next/image"

/** Generated from the expression pack by scripts/make-lucy-face.mjs. Never hand-edited. */
const FACE_SRC = "/lucy/face.webp"

/**
 * Named roles, so surfaces cite intent rather than inventing pixel values.
 *
 * 20px is a FLOOR, not a default that happens to be small. Rendered at 16px and inspected
 * magnified, her ears merge into the skull and the tan brow points — the single most
 * recognisable thing about her — disappear entirely; the result reads as a dark smudge
 * rather than a dog. At 20px the silhouette and the brow points both survive. The old
 * vector mark tolerated 12px because flat geometry downscales cleanly; photographic art
 * does not, so sites that used 12–16px were raised rather than carried over.
 */
export const LUCY_FACE_SIZES = {
  /** Inline with body text: status lines, links, sentences she speaks. The floor. */
  xs: 20,
  /** A button's leading icon, or a block heading. */
  sm: 24,
  /** Cards she owns — Mentor Notes and similar. */
  md: 28,
  /** Her avatar: compact cards, chat, empty states. */
  lg: 32,
} as const

export type LucyFaceSize = keyof typeof LUCY_FACE_SIZES

export function LucyFace({
  size = "sm",
  className = "",
  priority = false,
  decorative = false,
}: {
  /** A named role, or an explicit pixel box when a layout genuinely needs one. */
  size?: LucyFaceSize | number
  className?: string
  priority?: boolean
  /** Set when the face sits INSIDE something already labelled — a button whose
   *  accessible name is "Ask Lucy", say. Without it a screen reader announces her
   *  twice ("Ask Lucy, Lucy"), which is the caller's context read out as content. */
  decorative?: boolean
}) {
  const px = typeof size === "number" ? size : LUCY_FACE_SIZES[size]

  return (
    <Image
      src={FACE_SRC}
      alt={decorative ? "" : "Lucy"}
      aria-hidden={decorative || undefined}
      width={px}
      height={px}
      priority={priority}
      // The asset is square with a transparent background, so it needs no mask and drops
      // straight into a flex row next to text. `shrink-0` because every caller is such a
      // row, and a squashed face was the first thing to go wrong without it.
      className={`shrink-0 ${className}`}
      style={{ width: px, height: px }}
    />
  )
}
