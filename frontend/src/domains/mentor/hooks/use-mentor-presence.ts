/*
 * Praxis924 — shared hook for Lucy's ambient presence (Mentor OS, ADR 0020).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * One place to pull `GET /mentor/presence`, so the presence card and the floating
 * launcher render the SAME evolving Lucy on a page.
 *
 * AMBIENT SEMANTICS (L1/L8, Article VII) — unchanged and deliberately unlike the
 * Journey's: a fetch failure leaves Lucy **silently absent**, never an error surface.
 * An ambient presence that shouts on a blip is a push, and pushes must be earned. So
 * there is no error UI here and no retry button; that is the law, not an omission.
 *
 * What was missing was quieter: a single failed request silenced Lucy for the whole
 * SESSION. Silence is the right thing to show; permanent silence after one blip is not
 * a decision anyone made. Hence two behaviours below, both invisible when they work —
 * a bounded retry, and a refresh when the tab comes back.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"

import { useAuthStore } from "@/shared/session/use-auth-store"
import { mentorService, MentorPresence } from "../api/mentor-service"

/** Two extra attempts, backing off. Enough to ride out a blip, few enough that a real
 *  outage is not hammered by every mounted surface on the page. */
const RETRY_DELAYS_MS = [1200, 4000]

/** Presence is time-dependent — a return-after-gap note is literally a statement about
 *  elapsed time — so a tab left open overnight must not keep yesterday's line. */
const STALE_AFTER_MS = 10 * 60 * 1000

export function useMentorPresence(
  surface: "dashboard" | "learn" | "progress" | "practice" = "dashboard",
): MentorPresence | null {
  const token = useAuthStore((s) => s.token)
  const [presence, setPresence] = useState<MentorPresence | null>(null)
  const fetchedAt = useRef(0)

  const load = useCallback(
    async (signal: { cancelled: boolean }) => {
      for (let attempt = 0; attempt <= RETRY_DELAYS_MS.length; attempt++) {
        try {
          const p = await mentorService.presence(surface)
          if (signal.cancelled) return
          fetchedAt.current = Date.now()
          setPresence(p)
          return
        } catch {
          // Ambient: no error state, no toast, nothing the learner can see. We simply
          // try again shortly, and if that fails too, Lucy stays quiet — which is the
          // correct outcome, just not one we want a single dropped packet to cause.
          const delay = RETRY_DELAYS_MS[attempt]
          if (delay === undefined || signal.cancelled) return
          await new Promise((r) => setTimeout(r, delay))
          if (signal.cancelled) return
        }
      }
    },
    [surface],
  )

  useEffect(() => {
    if (!token) {
      setPresence(null)
      return
    }
    const signal = { cancelled: false }
    load(signal)

    // Coming back to the tab re-asks. Without this, a learner who leaves the app open
    // for a day is greeted by a line computed for a different day — and "good to see
    // you again" is exactly the sentence that must not be stale.
    const onVisible = () => {
      if (document.visibilityState !== "visible") return
      if (Date.now() - fetchedAt.current < STALE_AFTER_MS) return
      load(signal)
    }
    document.addEventListener("visibilitychange", onVisible)

    return () => {
      signal.cancelled = true
      document.removeEventListener("visibilitychange", onVisible)
    }
  }, [token, surface, load])

  return presence
}
