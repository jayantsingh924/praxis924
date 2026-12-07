/*
 * Praxis924 — admin: Learning Path research-pack state (load, poll, build, enable/disable).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { FrameworkResearch, ResearchRun } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"
import {
  ResearchVerdict,
  resolveResearchState,
  shouldPoll,
} from "../_lib/research-state"

export interface UseResearch {
  research: FrameworkResearch | null
  verdict: ResearchVerdict
  loading: boolean
  building: boolean
  togglingId: string | null
  error: string | null
  setError: (e: string | null) => void
  /** Returns the run the API handed back, so a caller can tell a NEW build from the
   *  persist-once case where an existing ready pack's finished run is returned and nothing was
   *  rebuilt. Null when the request failed (the error is already on `error`). */
  build: (pinnedVersion?: string) => Promise<ResearchRun | null>
  setTrustedSources: (enabled: boolean) => Promise<void>
  refresh: () => Promise<void>
}

const POLL_MS = 5000

export function useResearch(fwId: string): UseResearch {
  const [research, setResearch] = useState<FrameworkResearch | null>(null)
  const [loading, setLoading] = useState(true)
  const [building, setBuilding] = useState(false)
  const [togglingId, setTogglingId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  // Guards a double-click on build/toggle the same way useDataSources guards delete —
  // the second request races the first and surfaces a spurious failure.
  const busyRef = useRef(false)

  const refresh = useCallback(async () => {
    setResearch(await adminService.getFrameworkResearch(fwId))
  }, [fwId])

  useEffect(() => {
    let cancelled = false
    refresh()
      .catch((err) => {
        if (!cancelled) setError(extractError(err, "Failed to load research state"))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [refresh])

  const verdict = resolveResearchState(research)

  // Poll only while a build is in flight. Never while research is disabled platform-wide:
  // nothing in the admin console can change that state, so polling would be pure noise.
  const polling = shouldPoll(verdict)
  useEffect(() => {
    if (!polling) return
    const t = setInterval(() => {
      refresh().catch(() => {
        /* transient — the next tick retries */
      })
    }, POLL_MS)
    return () => clearInterval(t)
  }, [polling, refresh])

  const build = useCallback(
    async (pinnedVersion?: string) => {
      if (busyRef.current) return null
      busyRef.current = true
      setBuilding(true)
      setError(null)
      try {
        const run = await adminService.buildResearchPack(fwId, {
          pinned_version: pinnedVersion?.trim() || null,
        })
        // Re-read immediately so the panel flips to "building" without waiting a poll tick.
        await refresh()
        return run
      } catch (err) {
        setError(extractError(err, "Failed to start the research build"))
        return null
      } finally {
        busyRef.current = false
        setBuilding(false)
      }
    },
    [fwId, refresh],
  )

  /**
   * The path-level "use external trusted sources" switch. Deliberately implemented as the
   * pack kill switch rather than a new per-framework setting: `_usable_research_pack()`
   * already filters on `is_disabled`, so this is the same state generation reads. A second
   * switch over one behaviour would drift and then disagree about which one applies.
   */
  const setTrustedSources = useCallback(
    async (enabled: boolean) => {
      // Enabling has to target a disabled pack — `active_pack_id` is null in that state by
      // definition, so the verdict's pack is the one to act on.
      const target = verdict.pack || (research?.packs || []).find((p) => p.is_disabled)
      if (!target || busyRef.current) return
      busyRef.current = true
      setTogglingId(target.id)
      setError(null)
      try {
        if (enabled) await adminService.enableResearchPack(target.id)
        else await adminService.disableResearchPack(target.id)
        await refresh()
      } catch (err) {
        setError(
          extractError(err, `Failed to ${enabled ? "enable" : "disable"} trusted sources`),
        )
      } finally {
        busyRef.current = false
        setTogglingId(null)
      }
    },
    [verdict.pack, research, refresh],
  )

  return {
    research,
    verdict,
    loading,
    building,
    togglingId,
    error,
    setError,
    build,
    setTrustedSources,
    refresh,
  }
}
