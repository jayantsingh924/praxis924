/*
 * Praxis924 — shared hook for Lucy's ambient presence (Mentor OS, ADR 0020).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * One place to pull `GET /mentor/presence`, so the presence card and the floating
 * launcher render the SAME evolving Lucy on a page. Ambient + read-only (L1/L8):
 * a fetch failure leaves Lucy silently absent, never an error surface — an ambient
 * presence that shouts on a blip is a push, and pushes must be earned (Article VII).
 */
"use client"

import { useEffect, useState } from "react"

import { useAuthStore } from "../store/use-auth-store"
import { mentorService, MentorPresence } from "./mentor-service"

export function useMentorPresence(
  surface: "dashboard" | "learn" | "progress" | "practice" = "dashboard",
): MentorPresence | null {
  const token = useAuthStore((s) => s.token)
  const [presence, setPresence] = useState<MentorPresence | null>(null)

  useEffect(() => {
    if (!token) {
      setPresence(null)
      return
    }
    let cancelled = false
    mentorService
      .presence(surface)
      .then((p) => {
        if (!cancelled) setPresence(p)
      })
      .catch(() => {
        /* ambient: Lucy stays silent on failure, never an error box */
      })
    return () => {
      cancelled = true
    }
  }, [token, surface])

  return presence
}
