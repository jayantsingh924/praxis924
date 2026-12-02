/*
 * Text-only Lucy placeholder for the public code snapshot.
 * Replace it only after the illustration pack's source and license are cleared.
 */
"use client"

import { LucyFace, LUCY_FACE_SIZES } from "./lucy-face"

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

export const LUCY_SIZES = {
  xs: 20,
  sm: 28,
  md: 96,
  lg: 180,
  xl: 280,
} as const

export type LucySize = keyof typeof LUCY_SIZES

export function LucyExpression({
  expression = "neutral",
  size = "md",
  className = "",
  priority = false,
}: {
  expression?: LucyExpressionName
  size?: LucySize | number
  className?: string
  priority?: boolean
}) {
  const px = typeof size === "number" ? size : LUCY_SIZES[size]
  const faceSize = px <= 32 ? Math.max(px, LUCY_FACE_SIZES.xs) : px

  return (
    <LucyFace
      size={faceSize}
      className={className}
      priority={priority}
      dataExpression={expression}
    />
  )
}
