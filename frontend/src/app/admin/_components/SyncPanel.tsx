/*
 * Praxis924 — admin: Canonical Content Synchronization (CCSS, ADR 0016).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
 *
 * PURE RENDERER. It renders exactly what the /admin/sync/* endpoints return — state, selectable,
 * recommended_action — and never computes sync state itself (Developer Contract §2). The only
 * local state is presentation: expansion, the hide-in-sync toggle and the selection set. Refreshes
 * keep the current view and dim it (no full blank), so applying/re-checking feels smooth.
 *
 * LAYOUT RULE (owner, 2026-08-06): sync is a MAINTENANCE task, not the page's primary one — it
 * collapses to a single summary row and only opens on demand. The pending list scrolls inside a
 * bounded box, so 6 pending items and 600 cost the same page height.
 */
"use client"

import { useEffect, useState } from "react"
import {
  GitBranch, RefreshCw, AlertTriangle, ChevronDown, ChevronRight, BookOpen, X,
} from "lucide-react"
import {
  adminService, extractError, SyncStatus, SyncDiff, SyncArtifact, SyncCapabilities, SyncRunRow,
} from "../../../services/admin-service"

const STATE_META: Record<string, { label: string; cls: string }> = {
  pool_ahead: { label: "POOL → DB", cls: "text-amber-300 border-amber-400/30 bg-amber-400/10" },
  db_ahead: { label: "DB → POOL", cls: "text-sky-300 border-sky-400/30 bg-sky-400/10" },
  // NOT the red conflict styling: unmanaged is not a conflict, it is content the pool has never
  // been given. And never phrase it as an error or hint at deletion — the only offered remedy is
  // canonicalising it (backend sends `sync_to_pool`).
  unmanaged: { label: "OUTSIDE POOL", cls: "text-violet-300 border-violet-400/30 bg-violet-400/10" },
  diverged: { label: "DIVERGED", cls: "text-red-300 border-red-400/40 bg-red-500/10" },
}

/** Renders an unrecognised state as a plain label instead of crashing on `undefined.label`.
 *  This is presentation only — it decides nothing about sync (Contract §2); it exists so a state
 *  added by a newer backend degrades to a readable chip rather than a blank admin page. */
const stateMeta = (state: string) =>
  STATE_META[state] ?? {
    label: state.replace(/_/g, " ").toUpperCase(),
    cls: "text-on-surface-variant border-outline-variant/30 bg-on-surface-variant/10",
  }

/** Everything not `in_sync`. Must match the backend's `synced` verdict, which also counts
 *  `unmanaged` — otherwise the badge and this panel disagree about the same payload. */
const changedCount = (s: {
  pool_ahead: number
  db_ahead: number
  unmanaged: number
  diverged: number
}) => s.pool_ahead + s.db_ahead + s.unmanaged + s.diverged

/** One headline number. Pending leads (it is the only actionable one); conflicts only
 * shout when they exist — a permanent red "0" trains people to ignore red. */
function Stat({ value, label, tone }: { value: number; label: string; tone: "warn" | "ok" | "bad" }) {
  const cls =
    tone === "warn" ? "text-amber-300" : tone === "bad" ? "text-red-300" : "text-emerald-300"
  return (
    <div className="min-w-[84px]">
      <p className={`text-2xl font-bold leading-none ${value === 0 && tone !== "ok" ? "text-on-surface-variant/50" : cls}`}>
        {value}
      </p>
      <p className="text-[11px] uppercase tracking-wide text-on-surface-variant mt-1">{label}</p>
    </div>
  )
}

export default function SyncPanel({ onPending }: { onPending?: (n: number) => void } = {}) {
  const [status, setStatus] = useState<SyncStatus | null>(null)
  const [diffs, setDiffs] = useState<Record<string, SyncDiff>>({})
  const [loading, setLoading] = useState(true)
  const [open, setOpen] = useState(false)          // maintenance task → closed by default
  const [historyOpen, setHistoryOpen] = useState(false)
  const [hideInSync, setHideInSync] = useState(true)
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [applying, setApplying] = useState(false)
  const [applyMsg, setApplyMsg] = useState<string | null>(null)
  const [caps, setCaps] = useState<SyncCapabilities | null>(null)
  const [history, setHistory] = useState<SyncRunRow[]>([])
  const [checkedAt, setCheckedAt] = useState<Date | null>(null)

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
      setCheckedAt(new Date())
      setSelected(new Set())
      onPending?.(changedCount(s.counts))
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
      <div className="rounded-xl border border-[#3a4a40]/30 p-4 text-sm text-on-surface-variant">
        {loading ? "Checking content-pool sync status…" : null}
      </div>
    )

  const c = status.counts
  const pending = changedCount(c)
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
    <div className="rounded-xl border border-[#3a4a40]/30 bg-surface">
      {/* ── Summary row: the whole panel when collapsed ─────────────────────── */}
      <div className="flex items-center gap-3 px-4 py-3">
        <button
          onClick={() => setOpen((v) => !v)}
          className="flex items-center gap-2 min-w-0 flex-1 text-left group"
          aria-expanded={open}
        >
          {open ? (
            <ChevronDown className="w-4 h-4 text-on-surface-variant shrink-0" />
          ) : (
            <ChevronRight className="w-4 h-4 text-on-surface-variant shrink-0" />
          )}
          <GitBranch className="w-4 h-4 text-on-surface-variant shrink-0" />
          <div className="min-w-0">
            <h3 className="font-bold text-on-surface truncate group-hover:text-primary transition-colors leading-tight">
              Sync Status
            </h3>
            <p className="text-[11px] text-on-surface-variant truncate">
              {outOfSync ? `${pending} item${pending === 1 ? "" : "s"} waiting to sync` : "Everything synchronized"}
            </p>
          </div>
          {caps && (
            <span
              className={`hidden sm:inline text-[10px] px-2 py-0.5 rounded-full border shrink-0 capitalize ${
                caps.environment === "production"
                  ? "text-emerald-300 border-emerald-400/30 bg-emerald-400/10"
                  : "text-sky-300 border-sky-400/30 bg-sky-400/10"
              }`}
            >
              {caps.environment}
            </span>
          )}
        </button>
        <span
          className={`text-xs font-bold px-2.5 py-1 rounded-full border shrink-0 ${
            outOfSync
              ? "text-amber-300 border-amber-400/40 bg-amber-400/10"
              : "text-emerald-300 border-emerald-400/40 bg-emerald-400/10"
          }`}
        >
          {outOfSync ? `⚠ ${pending} Pending` : "🟢 Synced"}
        </span>
        <button
          onClick={load}
          disabled={busy}
          className="text-on-surface-variant hover:text-on-surface disabled:opacity-60 shrink-0"
          title="Re-check"
        >
          <RefreshCw className={`w-4 h-4 transition-transform ${loading ? "animate-spin" : ""}`} />
        </button>
      </div>

      {/* ── Everything below opens on demand ────────────────────────────────── */}
      {open && (
        <div
          className={`border-t border-[#3a4a40]/20 px-4 py-4 transition-opacity duration-300 ${
            busy ? "opacity-50 pointer-events-none" : "opacity-100"
          }`}
        >
          <div className="flex flex-wrap items-end justify-between gap-4">
            {outOfSync ? (
              /* `flex-wrap` + gap-x/gap-y: four tiles overflow a phone in one row. */
              <div className="flex flex-wrap gap-x-6 gap-y-3">
                <Stat value={pending} label="Pending" tone="warn" />
                <Stat value={c.in_sync} label="Synced" tone="ok" />
                {/* Only when it exists — a permanent "0 outside pool" is noise, and this tile is
                    here to be noticed on the environments that actually have some. */}
                {c.unmanaged > 0 && <Stat value={c.unmanaged} label="Outside pool" tone="warn" />}
                <Stat value={c.diverged} label="Conflicts" tone="bad" />
              </div>
            ) : (
              /* Nothing to act on: one calm line beats three counters, two of them zero. */
              <div className="min-w-0">
                <p className="text-sm font-semibold text-emerald-300">🟢 Everything is synchronized</p>
                <p className="text-xs text-on-surface-variant mt-0.5">
                  <b className="text-on-surface">{c.in_sync}</b> items verified
                  {checkedAt && <> · last checked {checkedAt.toLocaleTimeString()}</>}
                </p>
              </div>
            )}
            {!outOfSync && (
              <button
                onClick={load}
                disabled={busy}
                className="h-9 px-3 inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/30 text-sm text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-60"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Refresh
              </button>
            )}
            {outOfSync && (
              <div className="flex items-center gap-2">
                <button
                  onClick={load}
                  disabled={busy}
                  className="h-9 px-3 inline-flex items-center gap-2 rounded-lg border border-[#3a4a40]/30 text-sm text-on-surface hover:border-primary/40 hover:bg-[#1d2a23] transition-all disabled:opacity-60"
                >
                  <RefreshCw className="w-3.5 h-3.5" /> Refresh
                </button>
                <button
                  onClick={apply}
                  disabled={applying || selected.size === 0}
                  className="h-9 px-3.5 rounded-lg bg-primary text-on-surface text-sm font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {applying ? "Syncing…" : `Review & Sync${selected.size ? ` (${selected.size})` : ""}`}
                </button>
              </div>
            )}
          </div>

          {outOfSync && (
            <>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                <p className="text-xs font-semibold text-on-surface-variant">Pending changes</p>
                <div className="flex flex-wrap items-center gap-4">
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
              </div>

              {/* Bounded, scrollable — 6 pending items and 600 cost the same page height. */}
              <div className="mt-2 max-h-[300px] overflow-y-auto rounded-lg border border-[#3a4a40]/25 bg-[#0f1714]">
                {/* Sticky selection bar: stays visible while the list scrolls under it. */}
                {selected.size > 0 && (
                  <div className="sticky top-0 z-10 flex items-center justify-between gap-3 px-3 py-2 bg-[#152019] border-b border-[#3a4a40]/30 backdrop-blur">
                    <span className="text-xs font-semibold text-on-surface">{selected.size} selected</span>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={apply}
                        disabled={applying}
                        className="h-7 px-3 rounded-md bg-primary text-on-surface text-xs font-semibold hover:bg-primary/90 transition-colors disabled:opacity-50"
                      >
                        {applying ? "Syncing…" : "Sync"}
                      </button>
                      <button
                        onClick={() => setSelected(new Set())}
                        className="h-7 px-2 inline-flex items-center gap-1 rounded-md border border-[#3a4a40]/40 text-xs text-on-surface-variant hover:text-on-surface transition-colors"
                      >
                        <X className="w-3 h-3" /> Clear
                      </button>
                    </div>
                  </div>
                )}

                <div className="p-3 space-y-3">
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
                          <ul className="space-y-0.5 pl-6">
                            {d.artifacts.map((a) => {
                              const k = keyOf(sc.scope, a)
                              const m = stateMeta(a.state)
                              return (
                                <li
                                  key={k}
                                  className="flex items-center gap-2 text-sm rounded px-1.5 py-1 -mx-1.5 hover:bg-[#1d2a23]/60 transition-colors"
                                >
                                  <input
                                    type="checkbox"
                                    disabled={!a.selectable}
                                    checked={selected.has(k)}
                                    onChange={() => toggle(k)}
                                    className="disabled:opacity-30 shrink-0"
                                    title={
                                      a.selectable
                                        ? a.recommended_action
                                        : a.state === "unmanaged"
                                          // Not "review required": nothing is wrong with it. The pool
                                          // simply has no copy, and first canonicalisation of a whole
                                          // domain is deliberate, so it stays out of bulk select.
                                          ? "outside the canonical pool — canonicalise this scope deliberately"
                                          : "manual review required"
                                    }
                                  />
                                  <BookOpen className="w-3.5 h-3.5 text-primary/60 shrink-0" />
                                  <span className="text-on-surface text-xs truncate min-w-0 flex-1">
                                    <span className="font-medium">{a.slug}</span>
                                    <span className="text-on-surface-variant/60 font-mono ml-1.5">{a.path}</span>
                                  </span>
                                  <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded border shrink-0 ${m.cls}`}>
                                    {m.label}
                                  </span>
                                  {a.state === "diverged" && (
                                    <AlertTriangle className="w-3.5 h-3.5 text-red-300 shrink-0" aria-label="manual review" />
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
              </div>

              <div className="mt-2.5 flex flex-wrap items-center gap-3">
                <span className="text-[11px] text-on-surface-variant">
                  Runs server-side Verify. Push (DB → Pool) is authoring-only.
                </span>
                {applyMsg && <span className="text-xs text-on-surface">{applyMsg}</span>}
              </div>
            </>
          )}

          {history.length > 0 && (
            <div className="mt-4 border-t border-[#3a4a40]/20 pt-3">
              <button
                onClick={() => setHistoryOpen((v) => !v)}
                className="flex items-center gap-1.5 text-xs font-semibold text-on-surface-variant hover:text-on-surface transition-colors"
                aria-expanded={historyOpen}
              >
                {historyOpen ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                Recent activity ({history.length})
              </button>
              {historyOpen && (
                <ul className="mt-2 space-y-1 max-h-[220px] overflow-y-auto">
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
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
