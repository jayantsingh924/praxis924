/*
 * Praxis924 — derive Lucy's face asset from her canonical expression art.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * public/lucy/face.webp is GENERATED, not drawn. It is a crop of public/lucy/neutral.webp,
 * which stays the single source of truth for what she looks like — so this does not violate
 * the "NO NEW ARTWORK" rule in domains/mentor/components/lucy-expression.tsx. If the expression pack is
 * ever redrawn, re-run this instead of hand-editing the face:
 *
 *     node frontend/scripts/make-lucy-face.mjs
 *
 * WHY A SEPARATE ASSET rather than CSS-cropping the pack at render time: the eleven
 * expressions do not share a framing. Measured, their content aspect ratios run 0.64–0.80
 * and the head sits anywhere from 13% to 30% down the frame, because poses differ (welcome
 * and celebration raise her paws, teaching turns her body). One set of crop offsets cannot
 * serve all of them, and eleven sets of magic numbers in a component is worse than one
 * pre-cropped file.
 *
 * The crop box below was measured off neutral.webp (357x561): her head spans x 0..290,
 * y 6..154. The square runs from the top of her ears down through the hoodie shoulders, so
 * the result reads as a portrait rather than a floating head.
 */
import sharp from "sharp"

const SRC = "public/lucy/neutral.webp"
const OUT = "public/lucy/face.webp"

/** Head centre x, in source pixels. */
const FACE_CX = 145
/** Square side: head + a little chest. */
const SIDE = 300
const TOP = 0
/** Rendered at 16–40px, so 256 covers 3x DPR with room to spare. */
const OUTPUT_PX = 256

const left = Math.max(0, Math.round(FACE_CX - SIDE / 2))

await sharp(SRC)
  .extract({ left, top: TOP, width: SIDE, height: SIDE })
  .resize(OUTPUT_PX, OUTPUT_PX, { fit: "contain", background: { r: 0, g: 0, b: 0, alpha: 0 } })
  .webp({ quality: 92, alphaQuality: 100 })
  .toFile(OUT)

const meta = await sharp(OUT).metadata()
console.log(`wrote ${OUT} — ${meta.width}x${meta.height}, ${meta.size} bytes`)
