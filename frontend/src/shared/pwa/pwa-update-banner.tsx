/*
 * Praxis924 — "a new version is available" prompt, shown when the service
 * worker has a waiting (installed but not yet active) update.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { createPortal } from "react-dom"
import { RefreshCw } from "lucide-react"
import { useSwUpdate } from "./use-sw-update"

export function PwaUpdateBanner() {
  const { updateAvailable, applyUpdate } = useSwUpdate()

  if (!updateAvailable || typeof document === "undefined") return null

  return createPortal(
    <div className="fixed bottom-24 md:bottom-6 left-1/2 -translate-x-1/2 z-50 flex items-center gap-3 bg-[#18221d] border border-primary/30 rounded-xl px-4 py-3 shadow-xl text-sm">
      <span className="text-on-surface">A new version of Praxis924 is available.</span>
      <button
        onClick={applyUpdate}
        className="shrink-0 inline-flex items-center gap-1.5 bg-primary text-[#04261b] font-bold px-3 py-1.5 rounded-lg text-xs whitespace-nowrap"
      >
        <RefreshCw className="w-3.5 h-3.5" /> Refresh
      </button>
    </div>,
    document.body
  )
}
