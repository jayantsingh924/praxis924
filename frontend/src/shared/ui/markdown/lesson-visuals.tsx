/*
 * Praxis924 — Lesson visual components (LVS Level-2, slice 1 + layout pass).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Lessons author these as fenced blocks with a `visual:<kind>` language, e.g.
 * ```visual:flow ... ``` — markdown.tsx routes them here. The spec inside the
 * fence is line-based and human-readable ON PURPOSE: any renderer that doesn't
 * know these components shows a legible plain-text fallback, so lesson content
 * stays portable (the LVS "graceful fallback" rule).
 *
 * Kinds: flow · reveal · memory · bars · compare · tokens
 * All animation is CSS-only (viz-* classes in globals.css), triggered when the
 * visual scrolls into view, and disabled under prefers-reduced-motion.
 *
 * Layout rules (owner layout-pass ruling): visuals are DENSE — a diagram must
 * never cost more scroll than the prose it replaces. Flows run horizontal on
 * sm+ and stack only on phones; paddings stay tight; no fixed heights.
 */
"use client"

import { useEffect, useRef, useState } from "react"
import { ArrowDown, Check, RefreshCw, X } from "lucide-react"

/** Animate once, when ~a quarter of the visual is on screen. */
function useInView<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  const [inView, setInView] = useState(false)
  useEffect(() => {
    const el = ref.current
    if (!el || typeof IntersectionObserver === "undefined") {
      setInView(true)
      return
    }
    const obs = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setInView(true)
          obs.disconnect()
        }
      },
      { threshold: 0.25 },
    )
    obs.observe(el)
    return () => obs.disconnect()
  }, [])
  return { ref, inView }
}

/** First `# ...` line = title; returns [title, remaining non-empty lines]. */
function splitTitle(spec: string): [string | null, string[]] {
  const lines = spec.split("\n").map((l) => l.trimEnd())
  let title: string | null = null
  const rest: string[] = []
  for (const line of lines) {
    if (title === null && line.trim().startsWith("# ")) {
      title = line.trim().slice(2).trim()
      continue
    }
    rest.push(line)
  }
  return [title, rest]
}

function Frame({
  title, children, refEl,
}: { title: string | null; children: React.ReactNode; refEl: React.Ref<HTMLDivElement> }) {
  return (
    <div
      ref={refEl}
      data-drawing="visual"
      className="my-4 rounded-2xl border border-[#3a4a40]/40 bg-gradient-to-b from-[#131c17] to-[#0d1512] px-3.5 py-3.5 sm:px-5 shadow-[0_10px_36px_-18px_rgba(0,0,0,0.7)]"
    >
      {title && (
        <div className="mb-3 text-center text-[11px] font-semibold uppercase tracking-[0.16em] text-primary/70">
          {title}
        </div>
      )}
      {children}
    </div>
  )
}

/* ---------------------------------------------------------------- flow --
 * # Title
 * Step one
 * Step two ~loop        <- gets the "again & again" badge
 * Horizontal on sm+ (a 5-step flow costs one row, not 700px of scroll);
 * stacks vertically on phones.
 */
function FlowVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const steps = lines.filter((l) => l.trim().length > 0)
  return (
    <Frame title={title} refEl={ref}>
      <div className="flex flex-col items-center sm:flex-row sm:items-stretch sm:justify-center">
        {steps.map((raw, i) => {
          const loop = /~loop\s*$/.test(raw)
          const label = raw.replace(/~loop\s*$/, "").trim()
          return (
            <div
              key={i}
              className={`flex w-full flex-col items-center sm:w-auto sm:flex-1 sm:flex-row sm:items-center ${inView ? "viz-in" : "opacity-0"}`}
              style={{ animationDelay: `${i * 160}ms` }}
            >
              {i > 0 && (
                <ArrowDown className="my-0.5 h-3.5 w-3.5 shrink-0 text-primary/50 sm:mx-1 sm:my-0 sm:-rotate-90" />
              )}
              <div className="flex w-full max-w-sm flex-col items-center justify-center rounded-lg border border-[#3a4a40]/50 bg-[#18221d] px-3 py-2 text-center text-sm font-medium leading-snug text-on-surface sm:h-full sm:min-w-0 sm:flex-1">
                <span className="break-words">{label}</span>
                {loop && (
                  <span className="mt-0.5 flex items-center justify-center gap-1 text-[11px] font-normal text-primary/80">
                    <RefreshCw className="h-3 w-3" /> again &amp; again
                  </span>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </Frame>
  )
}

/* -------------------------------------------------------------- reveal --
 * # Title
 * Google? :: no
 * => The punchline shown after the checks.
 */
function RevealVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const rows = lines.filter((l) => l.includes("::"))
  const punch = lines.find((l) => l.trim().startsWith("=>"))?.replace(/^\s*=>\s*/, "")
  return (
    <Frame title={title} refEl={ref}>
      <div className="mx-auto flex max-w-md flex-col gap-1.5">
        {rows.map((row, i) => {
          const [q, verdict] = row.split("::").map((s) => s.trim())
          const yes = /^(yes|y|✓)$/i.test(verdict || "")
          return (
            <div
              key={i}
              className={`flex items-center justify-between gap-3 rounded-lg border border-[#3a4a40]/50 bg-[#18221d] px-3.5 py-2 ${inView ? "viz-in" : "opacity-0"}`}
              style={{ animationDelay: `${i * 220}ms` }}
            >
              <span className="text-sm text-on-surface">{q}</span>
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${yes ? "bg-emerald-500/15 text-emerald-400" : "bg-red-500/15 text-red-400"} ${inView ? "viz-pop" : "opacity-0"}`}
                style={{ animationDelay: `${i * 220 + 160}ms` }}
              >
                {yes ? <Check className="h-3.5 w-3.5" /> : <X className="h-3.5 w-3.5" />}
              </span>
            </div>
          )
        })}
        {punch && (
          <div
            className={`mt-0.5 rounded-lg border border-primary/30 bg-primary/[0.08] px-3.5 py-2 text-center text-sm font-medium text-on-surface ${inView ? "viz-in" : "opacity-0"}`}
            style={{ animationDelay: `${rows.length * 220 + 200}ms` }}
          >
            {punch}
          </div>
        )}
      </div>
    </Frame>
  )
}

/* -------------------------------------------------------------- memory --
 * # Title
 * slots: msg 1, msg 2, msg 3
 * used: 80
 * note: what happens on overflow
 */
function MemoryVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const get = (key: string) =>
    lines.find((l) => l.trim().toLowerCase().startsWith(`${key}:`))?.split(":").slice(1).join(":").trim()
  const slots = (get("slots") || "").split(",").map((s) => s.trim()).filter(Boolean)
  const used = Math.max(0, Math.min(100, parseInt(get("used") || "70", 10) || 70))
  const note = get("note")
  return (
    <Frame title={title} refEl={ref}>
      <div className="mx-auto max-w-md">
        <div className="flex flex-wrap justify-center gap-1">
          {slots.map((s, i) => (
            <span
              key={i}
              className={`rounded-md border px-2 py-0.5 text-xs font-medium ${i === 0 ? "border-red-500/40 bg-red-500/10 text-red-300 line-through decoration-red-400/70" : "border-[#3a4a40]/50 bg-[#18221d] text-on-surface"} ${inView ? "viz-pop" : "opacity-0"}`}
              style={{ animationDelay: `${i * 100}ms` }}
            >
              {s}
            </span>
          ))}
        </div>
        <div className="mt-2.5">
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#18221d] ring-1 ring-inset ring-[#3a4a40]/40">
            <div
              className={`h-full rounded-full bg-gradient-to-r from-primary/70 to-primary ${inView ? "viz-grow" : ""}`}
              style={{ width: inView ? `${used}%` : 0, animationDelay: `${slots.length * 100 + 120}ms` }}
            />
          </div>
          <div className="mt-1 flex justify-between text-[11px] text-on-surface-variant">
            <span>working memory used</span>
            <span className="font-semibold text-primary">{used}%</span>
          </div>
        </div>
        {note && (
          <p
            className={`mt-1.5 text-center text-xs leading-5 text-on-surface-variant ${inView ? "viz-in" : "opacity-0"}`}
            style={{ animationDelay: `${slots.length * 100 + 380}ms` }}
          >
            {note}
          </p>
        )}
      </div>
    </Frame>
  )
}

/* ---------------------------------------------------------------- bars --
 * # Title
 * Paris :: 70 :: usually wins
 */
function BarsVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const rows = lines
    .filter((l) => l.includes("::"))
    .map((l) => {
      const [label, pct, note] = l.split("::").map((s) => s.trim())
      return { label, pct: Math.max(0, Math.min(100, parseInt(pct, 10) || 0)), note }
    })
  const top = Math.max(...rows.map((r) => r.pct), 1)
  return (
    <Frame title={title} refEl={ref}>
      <div className="mx-auto flex max-w-md flex-col gap-2">
        {rows.map((r, i) => (
          <div key={i} className={inView ? "viz-in" : "opacity-0"} style={{ animationDelay: `${i * 140}ms` }}>
            <div className="mb-0.5 flex items-baseline justify-between gap-2">
              <span className={`text-sm font-semibold ${r.pct === top ? "text-on-surface" : "text-on-surface-variant"}`}>
                {r.label}
                {r.note && <span className="ml-2 text-[11px] font-normal text-on-surface-variant/80">{r.note}</span>}
              </span>
              <span className={`text-[13px] font-bold ${r.pct === top ? "text-primary" : "text-on-surface-variant/70"}`}>
                {r.pct}%
              </span>
            </div>
            <div className="h-3 w-full overflow-hidden rounded-full bg-[#18221d] ring-1 ring-inset ring-[#3a4a40]/40">
              <div
                className={`h-full rounded-full ${r.pct === top ? "bg-gradient-to-r from-primary/70 to-primary" : "bg-[#3a4a40]"} ${inView ? "viz-grow" : ""}`}
                style={{ width: inView ? `${r.pct}%` : 0, animationDelay: `${i * 140 + 100}ms` }}
              />
            </div>
          </div>
        ))}
      </div>
    </Frame>
  )
}

/* ------------------------------------------------------------- compare --
 * # Title
 * [A] Run 1          <- [A]/[B] neutral chip, [ok] green check, [no] red cross
 * "The Daily Grind"
 * ---
 * [B] Run 2
 * "Bean There, Brewed That"
 */
function CompareVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const sides: { badge: string; head: string; body: string[] }[] = []
  let current: { badge: string; head: string; body: string[] } | null = null
  for (const line of lines) {
    if (line.trim() === "---") {
      current = null
      continue
    }
    const m = line.match(/^\s*\[(\w+)\]\s*(.*)$/)
    if (m) {
      current = { badge: m[1], head: m[2], body: [] }
      sides.push(current)
    } else if (current && line.trim()) {
      current.body.push(line.trim())
    }
  }
  const badge = (b: string, i: number) => {
    if (/^(ok|yes)$/i.test(b)) return <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/15 text-emerald-400"><Check className="h-3 w-3" /></span>
    if (/^(no|x)$/i.test(b)) return <span className="flex h-5 w-5 items-center justify-center rounded-full bg-red-500/15 text-red-400"><X className="h-3 w-3" /></span>
    return <span className="flex h-5 w-5 items-center justify-center rounded-full bg-primary/15 text-[11px] font-bold text-primary">{b || String.fromCharCode(65 + i)}</span>
  }
  return (
    <Frame title={title} refEl={ref}>
      <div className="grid gap-2 sm:grid-cols-2">
        {sides.map((s, i) => (
          <div
            key={i}
            className={`rounded-lg border border-[#3a4a40]/50 bg-[#18221d] px-3 py-2 ${inView ? "viz-in" : "opacity-0"}`}
            style={{ animationDelay: `${i * 200}ms` }}
          >
            <div className="mb-1 flex items-center gap-2 text-[13px] font-semibold text-on-surface">
              {badge(s.badge, i)}
              {s.head}
            </div>
            <div className="flex flex-col gap-1 text-sm leading-6 text-on-surface-variant">
              {s.body.map((b, j) => {
                // Dialogue styling: "You:" = learner bubble (right), "AI:" =
                // model bubble (left). Dialogue must look like dialogue — code
                // fences stay reserved for actual code.
                const you = b.match(/^You:\s*(.*)$/)
                const ai = b.match(/^AI:\s*(.*)$/)
                if (you) {
                  return (
                    <p key={j} className="m-0 w-fit max-w-[85%] self-end rounded-xl rounded-br-sm border border-primary/25 bg-primary/[0.1] px-2 py-1 text-on-surface">
                      {you[1]}
                    </p>
                  )
                }
                if (ai) {
                  return (
                    <p key={j} className="m-0 w-fit max-w-[85%] self-start rounded-xl rounded-bl-sm border border-[#3a4a40]/60 bg-[#233029] px-2 py-1 text-on-surface">
                      {ai[1]}
                    </p>
                  )
                }
                return <p key={j} className="m-0">{b}</p>
              })}
            </div>
          </div>
        ))}
      </div>
    </Frame>
  )
}

/* -------------------------------------------------------------- tokens --
 * "I love AI"
 * I | love| AI
 * (blank line between examples)
 */
function TokensVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const groups: { text: string; chips: string[] }[] = []
  for (let i = 0; i < lines.length; i++) {
    const text = lines[i]?.trim()
    if (!text) continue
    const chips = (lines[i + 1] || "").split("|").map((c) => c.replace(/\n$/, ""))
    groups.push({ text, chips: chips.filter((c) => c.length > 0) })
    i++
  }
  let delay = 0
  return (
    <Frame title={title} refEl={ref}>
      <div className="mx-auto flex max-w-md flex-col gap-2.5">
        {groups.map((g, gi) => {
          const base = delay
          delay += 160 + g.chips.length * 120
          return (
            <div key={gi} className={`flex flex-wrap items-center gap-1.5 ${inView ? "viz-in" : "opacity-0"}`} style={{ animationDelay: `${base}ms` }}>
              <span className="text-sm text-on-surface">{g.text}</span>
              <ArrowDown className="h-3 w-3 -rotate-90 text-primary/50" />
              <span className="flex flex-wrap gap-1">
                {g.chips.map((c, ci) => (
                  <span
                    key={ci}
                    className={`rounded-md border border-primary/30 bg-primary/[0.08] px-1.5 py-0.5 font-mono text-[13px] text-primary ${inView ? "viz-pop" : "opacity-0"}`}
                    style={{ animationDelay: `${base + 120 + ci * 120}ms` }}
                  >
                    {c}
                  </span>
                ))}
              </span>
              <span className="rounded-full bg-[#18221d] px-1.5 py-0.5 text-[11px] font-semibold text-on-surface-variant ring-1 ring-inset ring-[#3a4a40]/50">
                {g.chips.length} token{g.chips.length === 1 ? "" : "s"}
              </span>
            </div>
          )
        })}
      </div>
    </Frame>
  )
}

/* ------------------------------------------------------------ spectrum --
 * # Title
 * left: Precision — temp 0.0
 * right: Creativity — temp 1.0+
 * leftitems: grading, extraction, "always the same"
 * rightitems: brainstorming, storytelling, "surprise me"
 * A two-ended dial: gradient track between two labeled poles with example
 * chips under each. The tradeoff-spine visual (temperature, sync/async,
 * merge/rebase, ...) — reused across curricula.
 */
function SpectrumVisual({ spec }: { spec: string }) {
  const { ref, inView } = useInView<HTMLDivElement>()
  const [title, lines] = splitTitle(spec)
  const get = (key: string) =>
    lines.find((l) => l.trim().toLowerCase().startsWith(`${key}:`))?.split(":").slice(1).join(":").trim() || ""
  const items = (v: string) => v.split(",").map((s) => s.trim()).filter(Boolean)
  const left = get("left")
  const right = get("right")
  const leftItems = items(get("leftitems"))
  const rightItems = items(get("rightitems"))
  const pole = (label: string, chips: string[], side: "l" | "r", delay: number) => (
    <div
      className={`flex max-w-[46%] flex-col gap-1.5 ${side === "l" ? "items-start text-left" : "items-end text-right"} ${inView ? "viz-in" : "opacity-0"}`}
      style={{ animationDelay: `${delay}ms` }}
    >
      <span className="text-sm font-semibold text-on-surface">{label}</span>
      <span className={`flex flex-wrap gap-1 ${side === "l" ? "" : "justify-end"}`}>
        {chips.map((c, i) => (
          <span key={i} className="rounded-md bg-[#18221d] px-1.5 py-0.5 text-[11px] text-on-surface-variant ring-1 ring-inset ring-[#3a4a40]/50">
            {c}
          </span>
        ))}
      </span>
    </div>
  )
  return (
    <Frame title={title} refEl={ref}>
      <div className="mx-auto max-w-lg">
        <div className="flex items-start justify-between gap-3">
          {pole(left, leftItems, "l", 0)}
          {pole(right, rightItems, "r", 180)}
        </div>
        <div className="relative mt-2.5">
          <div className="h-2.5 w-full rounded-full bg-gradient-to-r from-[#3a4a40] via-primary/40 to-primary ring-1 ring-inset ring-[#3a4a40]/40" />
          <div
            className={`absolute -top-[3px] h-4 w-4 rounded-full border-2 border-primary bg-[#0d1512] shadow ${inView ? "viz-pop" : "opacity-0"}`}
            style={{ left: "38%", animationDelay: "420ms" }}
          />
        </div>
        <div className="mt-1 flex justify-between text-[11px] text-on-surface-variant/70">
          <span>◄ turn down</span>
          <span>turn up ►</span>
        </div>
      </div>
    </Frame>
  )
}

const RENDERERS: Record<string, (p: { spec: string }) => React.ReactElement> = {
  flow: FlowVisual,
  reveal: RevealVisual,
  memory: MemoryVisual,
  bars: BarsVisual,
  compare: CompareVisual,
  tokens: TokensVisual,
  spectrum: SpectrumVisual,
}

/** Dispatcher used by markdown.tsx for ```visual:<kind> fences. Unknown kinds
 * fall back to a readable pre block — same behavior as a renderer that has
 * never heard of lesson visuals. */
export function LessonVisual({ kind, spec }: { kind: string; spec: string }) {
  const Renderer = RENDERERS[kind]
  if (!Renderer) {
    return (
      <pre data-drawing="visual" className="my-4 overflow-x-auto rounded-xl border border-[#3a4a40]/40 bg-[#0d1512] p-4 text-sm text-on-surface-variant">
        {spec}
      </pre>
    )
  }
  return <Renderer spec={spec} />
}
