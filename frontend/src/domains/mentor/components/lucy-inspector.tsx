/*
 * Praxis924 — Lucy constitutional inspector (development only).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Shows Lucy's live semantic state and, more importantly, WHICH LAW REFUSED WHAT.
 * The owner's directive for this build phase was "validate against the Constitution
 * continuously" — this is that, made observable: you can watch B4 refuse a premature
 * statement, or T-2 refuse a mid-task one, while using the app.
 *
 * Renders nothing in production. It is a development instrument, not a feature, and it
 * is NOT the learner-facing transparency required by C4 — that is a separate, real
 * surface (memory must be inspectable, correctable and refusable BY THE LEARNER).
 */
"use client"

import { useEffect, useState, useSyncExternalStore } from "react"

import { useLucyStore } from "../store/use-lucy-store"
import { recentRefusals, subscribeRefusals } from "../lib/lucy-state"

const EMPTY: readonly never[] = []

/** Opt-in per browser. Toggle with Ctrl+Shift+L; default OFF so sessions start clean. */
const INSPECTOR_KEY = "lucy.inspector"

export function LucyInspector() {
  const body = useLucyStore((s) => s.body)
  const language = useLucyStore((s) => s.language)
  const intent = useLucyStore((s) => s.intent)
  const ctx = useLucyStore((s) => s.ctx)

  const refusals = useSyncExternalStore(
    subscribeRefusals,
    () => recentRefusals(),
    () => EMPTY
  )

  const [open, setOpen] = useState(false)
  const [mounted, setMounted] = useState(false)
  // OFF by default, even in development.
  //
  // NODE_ENV alone was not enough: founder reviews and outsider sessions run against a
  // dev build, and an instrument panel floating over Lucy tells the viewer what she is
  // doing — which is exactly what an observation session must NOT do. The whole point of
  // the outsider test is whether someone can read her WITHOUT being told.
  //
  // A localStorage flag rather than an env var, because NEXT_PUBLIC_* is inlined at
  // build time (see CLAUDE.md) and would need a restart to flip — useless thirty
  // seconds before showing someone the screen.
  const [enabled, setEnabled] = useState(false)

  useEffect(() => {
    setMounted(true)
    try {
      setEnabled(localStorage.getItem(INSPECTOR_KEY) === "1")
    } catch {
      /* private mode / blocked storage — stay off */
    }
  }, [])

  // Ctrl+Shift+L toggles it and persists the choice, so a session can be cleaned or
  // re-armed instantly without a rebuild.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "l")) return
      e.preventDefault()
      setEnabled((prev) => {
        const next = !prev
        try {
          localStorage.setItem(INSPECTOR_KEY, next ? "1" : "0")
        } catch {
          /* ignore */
        }
        if (!next) setOpen(false)
        return next
      })
    }
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [])

  if (process.env.NODE_ENV === "production") return null
  if (!mounted || !enabled) return null

  // The most recent refusal is the useful one during prototype work: it names the law
  // that just stopped something and why. Shown inline so the loop can be driven without
  // opening anything.
  const last = refusals[0]

  return (
    <div className="fixed right-3 top-16 z-[60] font-mono text-[10px] leading-tight">
      {/* Always-visible compact overlay. Body / Intent / Language answer "where is she",
          Law / Reason answer "what did the Constitution just refuse". */}
      <button
        onClick={() => setOpen((v) => !v)}
        className="block w-44 text-left px-2 py-1.5 rounded border border-[#3a4a40]/50 bg-[#0f1714]/90 backdrop-blur space-y-0.5 hover:border-[#3a4a40]"
      >
        <Row k="body" v={body} />
        <Row k="intent" v={intent ?? "—"} />
        <Row k="language" v={language} />
        <div className="border-t border-[#3a4a40]/30 pt-0.5 mt-0.5">
          <Row k="law" v={last?.law ?? "—"} />
          <p className="text-on-surface-variant/60 break-words">
            {last?.reason ? last.reason.slice(0, 80) : "no refusal"}
          </p>
        </div>
      </button>

      {open && (
        <div className="mt-1 w-72 max-h-[60vh] overflow-y-auto rounded border border-[#3a4a40]/50 bg-[#0f1714]/95 p-2 space-y-2 backdrop-blur">
          <div>
            <Row k="surface" v={ctx.surface} />
            <Row k="hasObject" v={String(ctx.hasObject)} />
            <Row k="referent" v={String(ctx.hasOpenableReferent)} />
            <Row k="computing" v={String(ctx.isComputing)} />
            <Row k="lastValence" v={ctx.lastStatingValence ?? "—"} />
          </div>

          <div className="border-t border-[#3a4a40]/30 pt-1.5">
            <p className="text-on-surface-variant/60 mb-1">refused ({refusals.length})</p>
            {refusals.length === 0 && <p className="text-on-surface-variant/40">none yet</p>}
            {refusals.map((r, i) => (
              <div key={`${r.at}-${i}`} className="mb-1.5">
                <p className="text-amber-300">
                  {r.law} <span className="text-on-surface-variant/50">/{r.scope}</span>
                </p>
                <p className="text-on-surface-variant/70 break-words">{r.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <p className="flex justify-between gap-2">
      <span className="text-on-surface-variant/60">{k}</span>
      <span className="text-on-surface">{v}</span>
    </p>
  )
}
