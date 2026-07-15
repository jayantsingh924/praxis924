/*
 * Praxis924 — prompts a learner to pick a new technology track when the one
 * they selected during onboarding has been removed (deleted/deactivated).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 */
"use client"

import { useEffect, useState } from "react"
import { AlertTriangle, Loader2 } from "lucide-react"
import { contentService } from "../services/content-service"
import { authService } from "../services/auth-service"
import { roadmapService } from "../services/roadmap-service"
import { useAuthStore } from "../store/use-auth-store"
import type { Technology } from "../services/admin-service"

function humanize(slug: string): string {
  return slug.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
}

export function TrackReselectModal() {
  const user = useAuthStore((s) => s.user)
  const token = useAuthStore((s) => s.token)
  const setAuth = useAuthStore((s) => s.setAuth)
  const refreshToken = useAuthStore((s) => s.refreshToken)

  const [technologies, setTechnologies] = useState<Technology[] | null>(null)
  const [saving, setSaving] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const shouldShow = user?.learning_track_valid === false

  useEffect(() => {
    if (!shouldShow || technologies) return
    contentService.listTechnologies().then(setTechnologies).catch(() => setError("Couldn't load technologies. Try refreshing the page."))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [shouldShow])

  if (!shouldShow) return null

  const pick = async (slug: string) => {
    if (!token || saving) return
    setSaving(slug)
    setError(null)
    try {
      const updated = await authService.updateProfile({ learning_track: slug })
      setAuth(token, refreshToken || "", updated)
      // Rebuild the roadmap now, from the new track's real lessons — otherwise
      // the learner would keep seeing whatever was cached for the old/deleted
      // track until they separately found the Roadmap page's Regenerate button.
      roadmapService.generate().catch(() => {})
    } catch {
      setError("Couldn't save your choice. Please try again.")
      setSaving(null)
    }
  }

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className="w-full max-w-md max-h-[90vh] overflow-y-auto bg-[#18221d] border border-[#3a4a40]/30 rounded-2xl p-6 animate-fade">
        <div className="flex items-center gap-2 text-amber-300 mb-3">
          <AlertTriangle className="w-5 h-5 shrink-0" />
          <h2 className="font-bold text-base text-on-surface">Your track is no longer available</h2>
        </div>
        <p className="text-sm text-on-surface-variant leading-relaxed mb-5">
          "{humanize(user?.learning_track || "")}" was removed from the curriculum. Pick a new
          technology to keep your roadmap and dashboard pointed at real content — your other
          onboarding preferences (goal, focus areas, timeline) stay as they are.
        </p>

        {error && <p className="text-xs text-red-400 mb-3">{error}</p>}

        {!technologies ? (
          <div className="flex justify-center py-6">
            <Loader2 className="w-5 h-5 animate-spin text-primary" />
          </div>
        ) : technologies.length === 0 ? (
          <p className="text-xs text-on-surface-variant">No technologies available right now — check back later.</p>
        ) : (
          <div className="space-y-2 max-h-72 overflow-y-auto">
            {technologies.map((t) => (
              <button
                key={t.id}
                onClick={() => pick(t.slug)}
                disabled={!!saving}
                className="w-full text-left px-4 py-3 rounded-xl border border-[#3a4a40]/30 bg-[#0f1714] hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-50 flex items-center justify-between gap-3"
              >
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-on-surface truncate">{t.name}</p>
                  {t.description && <p className="text-xs text-on-surface-variant truncate mt-0.5">{t.description}</p>}
                </div>
                {saving === t.slug && <Loader2 className="w-4 h-4 animate-spin text-primary shrink-0" />}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
