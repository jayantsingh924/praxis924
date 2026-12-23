/*
 * Praxis924 — calm beta transparency strip (Experience phase; not architecture).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Sets expectations without competing with Today's Journey or Lucy. Not sticky,
 * not a modal — scrolls with the page. Dismiss persists in localStorage.
 */
"use client"

import { useEffect, useState } from "react"
import { usePathname } from "next/navigation"
import {
  dismissBetaBanner,
  isBetaBannerDismissed,
  shouldShowBetaBanner,
} from "./beta-banner-config"

export function BetaBanner() {
  const pathname = usePathname()
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    if (!shouldShowBetaBanner(pathname)) {
      setVisible(false)
      return
    }
    setVisible(!isBetaBannerDismissed())
  }, [pathname])

  if (!visible) return null

  return (
    <div
      role="status"
      aria-live="polite"
      className="shrink-0 w-full border-b border-[#3a4a40]/15 bg-[#151d19]/90 text-on-surface-variant"
    >
      <div className="px-gutter py-2 sm:py-2.5 flex items-center gap-x-4 justify-between max-w-container-max mx-auto w-full">
        {/* One line on a phone: the full sentence took five lines at 320px and pushed the
            learner's next step under the bottom nav (first-learner walkthrough, 10.3). */}
        <p className="text-xs sm:text-sm leading-relaxed min-w-0 flex-1">
          <span className="font-semibold text-on-surface">Praxis is in Beta.</span>
          <span className="hidden sm:inline">{" "}
            We&apos;re improving the experience every week based on learner feedback. Thanks for
            helping us shape the future of AI-guided learning.
          </span>
        </p>
        <button
          type="button"
          onClick={() => {
            dismissBetaBanner()
            setVisible(false)
          }}
          className="shrink-0 text-xs font-medium text-on-surface-variant hover:text-on-surface transition-colors rounded-md px-2 py-1 hover:bg-[#233029]/50"
        >
          Dismiss
        </button>
      </div>
    </div>
  )
}
