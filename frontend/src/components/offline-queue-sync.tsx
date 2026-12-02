/*
 * Praxis924 — foreground replay of the offline exercise-attempt queue
 * (Background Sync's fallback for Safari/Firefox, and a reliable complement
 * to it everywhere else since it goes through apiClient's token refresh).
 * Also renders a small "N pending sync" indicator when the queue is non-empty.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"
import { createPortal } from "react-dom"
import { CloudUpload } from "lucide-react"
import { flushQueuedAttempts, queueCount } from "../services/offline-queue"

export function OfflineQueueSync() {
  const [pending, setPending] = useState(0)

  useEffect(() => {
    const refreshCount = () => {
      queueCount().then(setPending).catch(() => {})
    }
    const flush = () => {
      flushQueuedAttempts().finally(refreshCount)
    }

    refreshCount()
    flush()

    window.addEventListener("online", flush)
    window.addEventListener("offline-queue-changed", refreshCount)
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible") flush()
    })

    return () => {
      window.removeEventListener("online", flush)
      window.removeEventListener("offline-queue-changed", refreshCount)
    }
  }, [])

  if (pending === 0 || typeof document === "undefined") return null

  return createPortal(
    <div className="fixed top-4 right-4 z-50 flex items-center gap-1.5 bg-[#18221d] border border-amber-500/30 rounded-full px-3 py-1.5 text-xs text-amber-300 shadow-lg">
      <CloudUpload className="w-3.5 h-3.5" />
      {pending} pending sync
    </div>,
    document.body
  )
}
