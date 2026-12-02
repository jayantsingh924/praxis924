// Copyright © 2026 Jayant Singh <jayantsingh924@gmail.com>. Proprietary — see LICENSE.
"use client"

import Link from "next/link"
import { Lock, ArrowRight } from "lucide-react"
import type { ReactNode } from "react"

interface GuestWallProps {
  /** Icon to show (pass a Lucide icon element) */
  icon?: ReactNode
  /** Feature name, e.g. "AI Roadmap" */
  feature: string
  /** One-line description of what this feature does */
  description: string
  /** Optional bullet points explaining what the user gets */
  bullets?: string[]
}

/**
 * Full-page guest wall shown instead of hard-redirecting to /login.
 * Keeps the guest in the app shell so they understand what they're missing.
 */
export function GuestWall({ icon, feature, description, bullets }: GuestWallProps) {
  return (
    <div className="flex items-center justify-center min-h-[60vh] px-4">
      <div className="max-w-md w-full text-center">
        {/* Icon */}
        <div className="w-16 h-16 rounded-2xl bg-primary/10 border border-primary/20 flex items-center justify-center mx-auto mb-6">
          {icon ?? <Lock className="w-7 h-7 text-primary" />}
        </div>

        {/* Heading */}
        <h2 className="text-2xl font-bold text-on-surface mb-3 tracking-tight">{feature}</h2>
        <p className="text-on-surface-variant text-sm leading-relaxed mb-6">{description}</p>

        {/* Bullets */}
        {bullets && bullets.length > 0 && (
          <ul className="text-left space-y-2 mb-8 bg-surface-container/50 rounded-xl p-5 border border-outline-variant/15">
            {bullets.map((b) => (
              <li key={b} className="flex items-start gap-2 text-sm text-on-surface-variant">
                <span className="w-1.5 h-1.5 rounded-full bg-primary flex-shrink-0 mt-1.5" />
                {b}
              </li>
            ))}
          </ul>
        )}

        {/* CTAs */}
        <div className="flex flex-col gap-3">
          <Link
            href="/register"
            className="w-full bg-primary text-on-primary py-3.5 rounded-xl font-bold flex items-center justify-center gap-2 hover:shadow-[0_0_20px_rgba(16,224,160,0.3)] transition-all active:scale-95 group"
          >
            Create free account
            <ArrowRight className="w-4 h-4 group-hover:translate-x-0.5 transition-transform" />
          </Link>
          <Link
            href="/login"
            className="w-full py-3 rounded-xl text-sm text-on-surface-variant hover:text-on-surface transition-colors border border-outline-variant/20 hover:border-outline-variant/40"
          >
            Sign in to existing account
          </Link>
        </div>

        <p className="mt-6 text-xs font-['JetBrains_Mono'] text-on-surface-variant/40 uppercase tracking-widest">
          Free tier · No credit card
        </p>
      </div>
    </div>
  )
}
