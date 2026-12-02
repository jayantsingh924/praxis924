/*
 * Text-only Lucy placeholder for the public code snapshot.
 * The original artwork is omitted pending source and rights review.
 */
"use client"

export const LUCY_FACE_SIZES = {
  xs: 20,
  sm: 24,
  md: 28,
  lg: 32,
} as const

export type LucyFaceSize = keyof typeof LUCY_FACE_SIZES

export function LucyFace({
  size = "sm",
  className = "",
  decorative = false,
  dataExpression,
}: {
  size?: LucyFaceSize | number
  className?: string
  priority?: boolean
  decorative?: boolean
  dataExpression?: string
}) {
  const px = typeof size === "number" ? size : LUCY_FACE_SIZES[size]

  return (
    <span
      role={decorative ? undefined : "img"}
      aria-label={decorative ? undefined : "Lucy"}
      aria-hidden={decorative || undefined}
      data-lucy-expression={dataExpression}
      className={`inline-flex shrink-0 items-center justify-center rounded-full border border-emerald-300/30 bg-emerald-900/80 font-semibold leading-none text-emerald-50 ${className}`}
      style={{ width: px, height: px, fontSize: Math.max(12, Math.round(px * 0.48)) }}
    >
      L
    </span>
  )
}
