/*
 * Praxis924 — Lucy's mark: her face, wherever she is represented.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * ONE representation. This exists because the onboarding screen — the one surface whose
 * entire job is to establish who she is — introduced her as a SPARKLE ICON while the
 * actual dog sat unconnected in a far corner. The character was a bystander at her own
 * introduction, and every other surface repeated the same split.
 *
 * Rule: anywhere Lucy speaks or is named, the mark is the dog. Never an abstract icon,
 * never a sparkle, never an alternative avatar. A generic "AI" glyph is fine for things
 * that are NOT Lucy (a generation action, an admin tool) — the prohibition is on
 * representing HER as something she is not.
 *
 * CHARACTER DNA, taken from the reference art (lucy.jpg) so the app and the brand are
 * one character rather than two:
 *   - black coat with TAN POINTS — the two tan brow dots are her single most
 *     recognisable feature and are load-bearing, not decoration
 *   - FLOPPY ears that hang beside the head (the earlier mark drew upright triangles,
 *     which read as a different breed entirely)
 *   - a long muzzle with tan along the lower jaw
 *   - brand green kept as an accent only (eyes), the way the reference uses it on the
 *     glasses and hood trim
 *
 * This is the static mark, not the body register. The body (components/lucy-body.tsx)
 * is the live presence with states; this is her face at rest for inline use in copy,
 * navigation and headers. They must never disagree about what she looks like.
 */
"use client"

/** Shared palette so the mark and the body register can never drift apart. */
export const LUCY_COAT = "#15181a"
export const LUCY_COAT_EDGE = "#2c3338"
export const LUCY_TAN = "#a9743f"
export const LUCY_EYE = "#5eead4"

export function LucyMark({
  size = 24,
  className = "",
}: {
  size?: number
  className?: string
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role="img"
      aria-label="Lucy"
      className={className}
    >
      <LucyHead />
    </svg>
  )
}

/**
 * The head, shared by the mark and the body register.
 *
 * Kept as one component on purpose: the two representations diverging is exactly the
 * failure Move 1 was fixing, and two copies of this geometry would drift within a week.
 */
export function LucyHead() {
  return (
    <g>
      {/* Floppy ears, hanging beside the head — behind the skull so they read as
          attached rather than stuck on. */}
      <path
        d="M18 22 C 12 26, 11 38, 16 44 C 20 40, 21 30, 22 26 Z"
        fill={LUCY_COAT}
        stroke={LUCY_COAT_EDGE}
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path
        d="M46 22 C 52 26, 53 38, 48 44 C 44 40, 43 30, 42 26 Z"
        fill={LUCY_COAT}
        stroke={LUCY_COAT_EDGE}
        strokeWidth="1.4"
        strokeLinejoin="round"
      />

      {/* Skull */}
      <path
        d="M32 12 C 42 12, 47 19, 47 28 C 47 36, 42 42, 32 42 C 22 42, 17 36, 17 28 C 17 19, 22 12, 32 12 Z"
        fill={LUCY_COAT}
        stroke={LUCY_COAT_EDGE}
        strokeWidth="1.5"
      />

      {/* Long muzzle with tan along the lower jaw — the reference's proportions, not the
          short round snout the first mark used. */}
      <path
        d="M25 34 C 25 30, 39 30, 39 34 C 39 42, 36 47, 32 47 C 28 47, 25 42, 25 34 Z"
        fill={LUCY_TAN}
        opacity="0.9"
      />
      <ellipse cx="32" cy="36" rx="3.4" ry="2.4" fill="#0f1113" />

      {/* TAN BROW POINTS — her signature. Two dots above the eyes, exactly as in the
          reference. If anything in this drawing must survive a redraw, it is these. */}
      <ellipse cx="25.5" cy="22.5" rx="3.1" ry="2.2" fill={LUCY_TAN} />
      <ellipse cx="38.5" cy="22.5" rx="3.1" ry="2.2" fill={LUCY_TAN} />

      {/* Eyes, open and level. No whale eye, no averted gaze — the mark carries the same
          rules as the body (grammar §6.2). Brand green as the accent. */}
      <circle cx="25.5" cy="27.5" r="3.2" fill="#0f1113" />
      <circle cx="38.5" cy="27.5" r="3.2" fill="#0f1113" />
      <circle cx="25.5" cy="27.5" r="1.5" fill={LUCY_EYE} />
      <circle cx="38.5" cy="27.5" r="1.5" fill={LUCY_EYE} />
    </g>
  )
}
