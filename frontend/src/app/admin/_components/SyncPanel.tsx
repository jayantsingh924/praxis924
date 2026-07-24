/*
 * Praxis924 — admin: Canonical Content Synchronization (CCSS, ADR 0016).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * PURE RENDERER. It renders exactly what the /admin/sync/* endpoints return — state, selectable,
 * recommended_action — and never computes sync state itself (Developer Contract §2). The only
 * local state is presentation: the hide-in-sync toggle and the selection set. Refreshes keep the
 * current view and dim it (no full blank), so applying/re-checking feels smooth, not jumpy.
 */
"use client"

import { useEffect, useState } from "react"
import { GitBranch, RefreshCw, AlertTriangle } from "lucide-react"
import {
  adminService, extractError, SyncStatus, SyncDiff, SyncArtifact, SyncCapabilities, SyncRunRow,
} from "../../../services/admin-service"

const STATE_META: Record<string, { label: string; cls: string }> = {
  pool_ahead: { label: "POOL → DB", cls: "text-amber-300 border-amber-400/30 bg-amber-400/10" },
  db_ahead: { label: "DB → POOL", cls: "text-sky-300 border-sky-400/30 bg-sky-400/10" },
  diverged: { label: "DIVERGED", cls: "text-red-300 border-red-400/40 bg-red-500/10" },
}

const changedCount = (s: { pool_ahead: number; db_ahead: number; diverged: number }) =>
  s.pool_ahead + s.db_ahead + s.diverged

export default function SyncPanel() {
  const [status, setStatus] = useState<SyncStatus | null>(null)
  const [diffs, setDiffs] = useState<Record<string, SyncDiff>>({})
  const [loading, setLoading] = useState(true)
  const [hideInSync, setHideInSync] = useState(true)
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [applying, setApplying] = useState(false)
  const [applyMsg, setApplyMsg] = useState<string | null>(null)
  const [caps, setCaps] = useState<SyncCapabilities | null>(null)
  const [history, setHistory] = useState<SyncRunRow[]>([])

  const load = async () => {
    setLoading(true)
    try {
      const s = await adminService.syncStatus()
      const changed = s.scopes.filter((sc) => changedCount(sc.summary) > 0)
      const results = await Promise.all(changed.map((sc) => adminService.syncDiff(sc.scope)))
      const map: Record<string, SyncDiff> = {}
      results.forEach((d) => (map[d.scope] = d))
      setDiffs(map)
      setStatus(s)
      setSelected(new Set())
      setCaps(await adminService.syncCapabilities().catch(() => null))
      setHistory(await adminService.syncHistory().catch(() => []))
    } catch {
      setStatus((prev) => prev) // best-effort refresh: keep the current view on failure
    } finally {
      setLoading(false)
    }
  }
  useEffect(() => {
    load()
  }, [])

  // First load only shows a light placeholder; every later refresh keeps the view (dims it).
  if (!status)
    return (
      <div className="rounded-xl border border-[#3a4a40]/30 p-5 text-sm text-on-surface-variant">
        {loading ? "Checking content-pool sync status…" : null}
      </div>
    )

  const c = status.counts
  const outOfSync = !status.synced
  const busy = loading || applying
  const keyOf = (scope: string, a: SyncArtifact) => `${scope}::${a.path}/${a.slug}`

  const selectableInScope = (scope: string) =>
    (diffs[scope]?.artifacts ?? []).filter((a) => a.selectable).map((a) => keyOf(scope, a))
  const allSelectable = status.scopes.flatMap((sc) => selectableInScope(sc.scope))

  const setKeys = (keys: string[], on: boolean) =>
    setSelected((prev) => {
      const n = new Set(prev)
      keys.forEach((k) => (on ? n.add(k) : n.delete(k)))
      return n
    })
  const toggle = (k: string) => setKeys([k], !selected.has(k))
  const scopeAll = (scope: string) => {
    const ks = selectableInScope(scope)
    return ks.length > 0 && ks.every((k) => selected.has(k))
  }
  const scopeSome = (scope: string) => selectableInScope(scope).some((k) => selected.has(k))
  const allSel = allSelectable.length > 0 && allSelectable.every((k) => selected.has(k))
  const someSel = allSelectable.some((k) => selected.has(k))

  // Dispatch each selected item to pull or push based on the BACKEND's recommended_action.
  const apply = async () => {
    const pull: Record<string, string[]> = {}
    const push: Record<string, string[]> = {}
    status.scopes.forEach((sc) => {
      diffs[sc.scope]?.artifacts.forEach((a) => {
        if (!selected.has(keyOf(sc.scope, a))) return
        const bucket =
          a.recommended_action === "sync_to_db" ? pull : a.recommended_action === "sync_to_pool" ? push : null
        if (bucket) (bucket[sc.scope] ||= []).push(`${a.path}/${a.slug}`)
      })
    })
    setApplying(true)
    setApplyMsg(null)
    try {
      for (const [scope, sel] of Object.entries(pull)) await adminService.syncPull(scope, sel)
      for (const [scope, sel] of Object.entries(push)) await adminService.syncPush(scope, sel)
      setApplyMsg("Synced and verified ✓")
      await load()
    } catch (e) {
      setApplyMsg(extractError(e, "Sync failed — verification did not pass or push is disabled here."))
    } finally {
      setApplying(false)
    }
  }

  return (
    <div className="rounded-xl border border-[#3a4a40]/30 bg-surface p-5">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 min-w-0">
          <GitBranch className="w-5 h-5 text-on-surface-variant shrink-0" />
          <h3 className="font-bold text-on-surface truncate">Canonical Content Synchronization</h3>
          {caps && (
            <span className="text-[10px] uppercase tracking-wide px-1.5 py-0.5 rounded border border-[#3a4a40]/40 text-on-surface-variant shrink-0">
              {caps.environment}
            </span>
          )}
        </div>
        <button
          onClick={load}
          disabled={busy}
          className="text-on-surface-variant hover:text-on-surface disabled:opacity-60 shrink-0"
          title="Re-check"
        >
          <RefreshCw className={`w-4 h-4 transition-transform ${loading ? "animate-spin" : ""}`} />
        </button>
      </div>

      {/* Content dims + locks during a refresh/apply instead of blanking — smooth, not jumpy. */}
      <div className={`transition-opacity duration-300 ${busy ? "opacity-50 pointer-events-none" : "opacity-100"}`}>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <span
            className={`text-xs font-bold px-2.5 py-1 rounded-full border transition-colors ${
              outOfSync
                ? "text-amber-300 border-amber-400/40 bg-amber-400/10"
                : "text-emerald-300 border-emerald-400/40 bg-emerald-400/10"
            }`}
          >
            {outOfSync ? "🟡 Out of Sync" : "🟢 Synced"}
          </span>
          <span className="text-xs text-on-surface-variant">
            Pool → DB: <b className="text-on-surface">{c.pool_ahead}</b>
          </span>
          <span className="text-xs text-on-surface-variant">
            DB → Pool: <b className="text-on-surface">{c.db_ahead}</b>
          </span>
          {c.diverged > 0 && (
            <span className="text-xs text-red-300">
              Diverged: <b>{c.diverged}</b>
            </span>
          )}
          <span className="text-xs text-on-surface-variant">
            In Sync: <b className="text-on-surface">{c.in_sync}</b>
          </span>
        </div>

        {outOfSync && (
          <>
            <div className="mt-3 flex flex-wrap items-center gap-4">
              <label className="flex items-center gap-2 text-xs text-on-surface cursor-pointer select-none">
                <input
                  type="checkbox"
                  ref={(el) => { if (el) el.indeterminate = someSel && !allSel }}
                  checked={allSel}
                  disabled={allSelectable.length === 0}
                  onChange={(e) => setKeys(allSelectable, e.target.checked)}
                />
                Select all ({allSelectable.length})
              </label>
              <label className="flex items-center gap-2 text-xs text-on-surface-variant cursor-pointer select-none">
                <input type="checkbox" checked={hideInSync} onChange={(e) => setHideInSync(e.target.checked)} />
                Hide in-sync
              </label>
            </div>

            <div className="mt-3 space-y-4">
              {status.scopes.map((sc) => {
                const changed = changedCount(sc.summary)
                if (hideInSync && changed === 0) return null
                const d = diffs[sc.scope]
                const scopeKeys = selectableInScope(sc.scope)
                return (
                  <div key={sc.scope}>
                    <label className="flex items-center gap-2 mb-1.5 cursor-pointer select-none w-fit">
                      <input
                        type="checkbox"
                        ref={(el) => { if (el) el.indeterminate = scopeSome(sc.scope) && !scopeAll(sc.scope) }}
                        checked={scopeAll(sc.scope)}
                        disabled={scopeKeys.length === 0}
                        onChange={(e) => setKeys(scopeKeys, e.target.checked)}
                      />
                      <span className="text-xs font-mono text-on-surface-variant">{sc.scope}</span>
                      <span className="text-[10px] text-on-surface-variant/50">({changed})</span>
                    </label>
                    {!d || d.artifacts.length === 0 ? (
                      <p className="text-xs text-emerald-300/70 pl-6">in sync</p>
                    ) : (
                      <ul className="space-y-1 pl-6">
                        {d.artifacts.map((a) => {
                          const k = keyOf(sc.scope, a)
                          const m = STATE_META[a.state]
                          return (
                            <li
                              key={k}
                              className="flex items-center gap-2 text-sm rounded px-1 -mx-1 hover:bg-[#1d2a23]/60 transition-colors"
                            >
                              <input
                                type="checkbox"
                                disabled={!a.selectable}
                                checked={selected.has(k)}
                                onChange={() => toggle(k)}
                                className="disabled:opacity-30 shrink-0"
                                title={a.selectable ? a.recommended_action : "manual review required"}
                              />
                              <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded border shrink-0 ${m.cls}`}>
                                {m.label}
                              </span>
                              <span className="text-on-surface font-mono text-xs truncate">
                                {a.path}/{a.slug}
                              </span>
                              {a.state === "diverged" && (
                                <span className="inline-flex items-center gap-1 text-[10px] text-red-300 shrink-0">
                                  <AlertTriangle className="w-3 h-3" /> manual review
                                </span>
                              )}
                            </li>
                          )
                        })}
                      </ul>
                    )}
                  </div>
                )
              })}
            </div>

            <div className="mt-4 flex flex-wrap items-center gap-3">
              <button
                onClick={apply}
                disabled={applying || selected.size === 0}
                className="px-3 py-1.5 rounded-lg bg-primary text-on-surface text-sm font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {applying ? "Syncing…" : `Sync Selected (${selected.size})`}
              </button>
              <span className="text-[11px] text-on-surface-variant">
                Runs server-side Verify. Push (DB → Pool) is authoring-only.
              </span>
              {applyMsg && <span className="text-xs text-on-surface">{applyMsg}</span>}
            </div>
          </>
        )}

        {history.length > 0 && (
          <div className="mt-5 border-t border-[#3a4a40]/20 pt-3">
            <p className="text-xs font-semibold text-on-surface-variant mb-2">Recent syncs</p>
            <ul className="space-y-1">
              {history.slice(0, 8).map((h) => (
                <li key={h.id} className="flex flex-wrap items-center gap-2 text-[11px] text-on-surface-variant">
                  <span className={h.result === "success" ? "text-emerald-300" : "text-red-300"}>
                    {h.result === "success" ? "✓" : "✕"}
                  </span>
                  <span className="uppercase font-semibold">{h.direction}</span>
                  <span className="font-mono">{h.scope}</span>
                  <span>
                    {h.verified}/{h.selected} verified
                  </span>
                  {h.duration_ms != null && <span>{h.duration_ms}ms</span>}
                  {h.finished_at && <span className="opacity-60">{new Date(h.finished_at).toLocaleString()}</span>}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  )
}
