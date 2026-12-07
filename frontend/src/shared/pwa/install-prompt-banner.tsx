/*
 * Praxis924 — dismissible "Install Praxis924" banner, shown only once the
 * browser has signaled installability via `beforeinstallprompt`.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { Download, X } from "lucide-react"
import { useInstallPrompt } from "./use-install-prompt"

export function InstallPromptBanner() {
  const { canInstall, promptInstall, dismiss } = useInstallPrompt()

  if (!canInstall) return null

  return (
    <div className="flex items-center justify-between gap-3 bg-primary/10 border border-primary/20 rounded-xl px-4 py-3 text-sm">
      <div className="flex items-center gap-2 min-w-0 text-on-surface">
        <Download className="w-4 h-4 text-primary shrink-0" />
        <span className="truncate">Install Praxis924 for quick, full-screen access.</span>
      </div>
      <div className="flex items-center gap-3 shrink-0">
        <button
          onClick={promptInstall}
          className="text-xs font-bold text-primary hover:underline whitespace-nowrap"
        >
          Install
        </button>
        <button
          onClick={dismiss}
          aria-label="Dismiss install prompt"
          className="text-on-surface-variant hover:text-on-surface transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}
