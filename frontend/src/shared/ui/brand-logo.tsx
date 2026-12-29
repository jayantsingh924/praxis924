/*
 * Praxis924 — shared brand mark (icon + wordmark), used identically on every
 * public-facing page so the logo never drifts between the marketing site and
 * the auth flow.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import { BRAND_MARK_PATH, BRAND_MARK_VIEWBOX } from "./brand-mark"

type BrandLogoProps = {
  size?: "sm" | "md"
  hideText?: boolean
  /** Pass false inside another link or button: nested <a> is invalid HTML and breaks hydration. */
  linked?: boolean
}

export function BrandLogo({ size = "md", hideText = false, linked = true }: BrandLogoProps) {
  const box = size === "sm" ? "w-8 h-8" : "w-9 h-9"
  const icon = size === "sm" ? "h-5" : "h-[22px]"
  const text = size === "sm" ? "text-lg" : "text-xl"

  const mark = (
    <>
      <span className={`${box} bg-primary rounded-lg flex items-center justify-center shadow-lg shadow-primary/20 shrink-0`}>
        <svg viewBox={BRAND_MARK_VIEWBOX} className={`${icon} w-auto text-on-primary`} aria-hidden="true">
          <path fill="currentColor" fillRule="evenodd" d={BRAND_MARK_PATH} />
        </svg>
      </span>
      {!hideText && (
        <span className={`${text} font-bold tracking-tight text-on-background font-['Geist']`}>
          Praxis<span className="text-primary">924</span>
        </span>
      )}
    </>
  )

  if (!linked) return <span className="inline-flex items-center gap-2.5 group">{mark}</span>
  return (
    <Link href="/" className="inline-flex items-center gap-2.5 group" aria-label={hideText ? "Praxis924 home" : undefined}>
      {mark}
    </Link>
  )
}
