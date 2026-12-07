/*
 * Praxis924 — admin: platform settings (research control).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useState } from "react"
import { AlertTriangle, BrainCircuit, Loader2, ShieldAlert } from "lucide-react"
import { adminService } from "@/domains/curriculum/api/admin-service"
import { type ResearchControlState } from "@/domains/curriculum/types"
import { extractError } from "@/shared/api/errors"

/**
 * The product on/off switch for research-augmented authoring.
 *
 * This page exists because enabling research used to mean editing `.env` and restarting the
 * backend — which an admin cannot do, and which got mistaken for a broken feature: a lesson
 * was regenerated, the system honestly reported STANDARD GENERATION, and the natural reading
 * was "research is broken" rather than "research is switched off".
 *
 * Three tiers decide whether research runs, and this page owns only the middle one:
 *   1. `RESEARCH_ENABLED` in the environment — an operator break-glass switch that can only
 *      ever force OFF. When engaged, this toggle cannot take effect and must not pretend to.
 *   2. this setting — the day-to-day product decision.
 *   3. each Learning Path's pack (build / enable / disable), on the Learning Path page.
 */
export default function AdminSettingsPage() {
  const [state, setState] = useState<ResearchControlState | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setState(await adminService.getResearchControl())
      setError(null)
    } catch (err) {
      setError(extractError(err, "Could not load platform settings"))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const toggle = async () => {
    if (!state) return
    setSaving(true)
    setError(null)
    try {
      setState(await adminService.setResearchControl(!state.platform_setting))
    } catch (err) {
      setError(extractError(err, "Could not save the setting"))
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center py-16">
        <Loader2 className="w-6 h-6 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-bold text-on-surface">Platform settings</h1>
      <p className="mt-1 text-sm text-on-surface-variant">
        Product-level switches. These take effect immediately — no restart.
      </p>

      {error && (
        <div
          data-testid="settings-error"
          className="mt-4 rounded-lg bg-red-500/10 border border-red-500/20 p-3 text-sm text-red-200"
        >
          {error}
        </div>
      )}

      <section
        data-testid="research-control"
        className="mt-6 rounded-lg bg-[#18221d] border border-[#3a4a40]/20 p-4"
      >
        <div className="flex items-start gap-3">
          <BrainCircuit className="w-5 h-5 text-violet-300 mt-0.5 shrink-0" />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 flex-wrap">
              <h2 className="text-base font-bold text-on-surface">Research-augmented authoring</h2>
              <span
                data-testid="research-resolved-state"
                className={`text-[10px] uppercase tracking-wider px-2 py-1 rounded ${
                  state?.active
                    ? "text-emerald-300 bg-emerald-500/15"
                    : "text-on-surface-variant bg-[#0f1714]"
                }`}
              >
                {state?.active ? "active" : "inactive"}
              </span>
            </div>
            <p className="mt-1.5 text-sm text-on-surface-variant">
              When on, a lesson whose Learning Path has a ready research pack is generated from
              that pack&apos;s licensed, version-pinned evidence instead of its short seed.
              Turning this on builds nothing and makes no external calls — building a pack stays
              an explicit action on each Learning Path.
            </p>

            {/* The kill switch is reported FIRST and separately: it is the one state an admin
                cannot resolve, so presenting the toggle as effective here would be a lie. */}
            {state?.kill_switch_engaged && (
              <div
                data-testid="research-kill-switch-notice"
                className="mt-3 rounded-lg bg-amber-500/10 border border-amber-500/20 p-3"
              >
                <p className="flex items-start gap-2 text-sm text-amber-200">
                  <ShieldAlert className="w-4 h-4 mt-0.5 shrink-0" />
                  <span>
                    <strong>Disabled by the operator kill switch.</strong> The environment sets{" "}
                    <code className="text-xs">RESEARCH_ENABLED=false</code>, which overrides this
                    setting and cannot be changed from the admin console. Your choice below is
                    still recorded and takes effect once the kill switch is lifted.
                  </span>
                </p>
              </div>
            )}

            {!state?.kill_switch_engaged && !state?.active && (
              <p
                data-testid="research-inactive-reason"
                className="mt-3 flex items-start gap-2 text-sm text-on-surface-variant"
              >
                <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0 text-amber-300" />
                Research is off. Lessons generate from their seed until this is turned on.
              </p>
            )}

            <div className="mt-4 flex items-center gap-3 flex-wrap">
              <button
                data-testid="research-toggle"
                onClick={toggle}
                disabled={saving}
                aria-pressed={!!state?.platform_setting}
                className={`h-9 px-4 inline-flex items-center gap-2 text-sm font-bold rounded-lg transition-all disabled:opacity-60 ${
                  state?.platform_setting
                    ? "bg-primary-container text-on-primary-container hover:bg-primary"
                    : "bg-[#0f1714] text-on-surface border border-[#3a4a40]/40 hover:border-primary/40"
                }`}
              >
                {saving && <Loader2 className="w-4 h-4 animate-spin" />}
                {state?.platform_setting ? "Research enabled" : "Enable research"}
              </button>
              <span className="text-xs text-on-surface-variant">
                stored setting:{" "}
                <span data-testid="research-stored-setting" className="font-mono">
                  {String(!!state?.platform_setting)}
                </span>
                {" · reason: "}
                <span data-testid="research-reason" className="font-mono">
                  {state?.reason}
                </span>
              </span>
            </div>

            {state?.updated_at && (
              <p className="mt-2 text-[11px] text-on-surface-variant/70">
                last changed {new Date(state.updated_at).toLocaleString()}
                {state.updated_by ? ` by ${state.updated_by.slice(0, 8)}` : ""}
              </p>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}
