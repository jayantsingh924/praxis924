/*
 * Praxis924 — shared brand mark (icon + wordmark), used identically on every
 * public-facing page so the logo never drifts between the marketing site and
 * the auth flow.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
import Link from "next/link"
import { Brain } from "lucide-react"

export function BrandLogo({ size = "md", hideText = false }: { size?: "sm" | "md"; hideText?: boolean }) {
  const box = size === "sm" ? "w-8 h-8" : "w-9 h-9"
  const icon = size === "sm" ? "w-5 h-5" : "w-5 h-5"
  const text = size === "sm" ? "text-lg" : "text-xl"

  return (
    <Link href="/" className="inline-flex items-center gap-2.5 group">
      <div className={`${box} bg-primary rounded-lg flex items-center justify-center shadow-lg shadow-primary/20 shrink-0`}>
        <Brain className={`${icon} text-on-primary`} />
      </div>
      {!hideText && (
        <span className={`${text} font-bold tracking-tight text-on-background font-['Geist']`}>
          Praxis<span className="text-primary">924</span>
        </span>
      )}
    </Link>
  )
}
