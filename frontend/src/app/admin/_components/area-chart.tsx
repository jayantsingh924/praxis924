/*
 * Praxis924 — admin: single-series daily area chart.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Replaces the 14-bar mini-charts. Two reasons it is an area chart and not bars:
 * 30 daily points read as a continuous trend (30 bars at card width are 6px slivers),
 * and an area makes a flat stretch obviously flat instead of looking like a rendering
 * bug.
 *
 * SINGLE SERIES, ONE HUE — deliberately, and it is a measured decision rather than a
 * stylistic one. Running the palette validator on this product's own tokens against
 * the card surface (#18221d):
 *   mint #10e0a0 ↔ teal #5eead4 → ΔE 8.2 normal vision   (hard fail, <15)
 *   mint #10e0a0 ↔ sand #ffb783 → ΔE 5.7 protanopia      (fail)
 * So no two brand hues can safely carry two series by colour alone. Every chart here
 * therefore plots one series and names it in the title, which also means no legend is
 * needed. Two measures never share a chart anyway — signups (tens) and logins
 * (hundreds) are different scales, and a dual y-axis is never the answer.
 *
 * Geometry is MEASURED, not a stretched viewBox: `preserveAspectRatio="none"` would
 * squash the dot markers into ellipses and distort the stroke. A ResizeObserver feeds
 * real pixel width so marks stay round and 2px stays 2px.
 */
"use client"

import { useRef, useState } from "react"
import { useIsoLayoutEffect } from "../../../components/motion/use-motion"
import type { DayCount } from "../../../services/admin-analytics-service"

const H = 150            // plot height in px
const PAD_T = 12         // headroom so the peak marker is never clipped
const PAD_B = 18         // room for the date axis
const PAD_R = 8          // room for the last marker
const AXIS_W = 26        // gutter for y labels

export function AreaChart({
  title,
  series,
  /** Mark colour. One hue per chart — see the file header. */
  hue = "#10e0a0",
  /** Shown when every point is zero, instead of a flat line that reads as broken. */
  emptyLabel = "Nothing recorded in this period",
  unit = "",
}: {
  title: string
  series: DayCount[]
  hue?: string
  emptyLabel?: string
  unit?: string
}) {
  const wrapRef = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(0)
  const [hover, setHover] = useState<number | null>(null)

  useIsoLayoutEffect(() => {
    const el = wrapRef.current
    if (!el) return
    const read = () => setW(el.clientWidth)
    read()
    const ro = new ResizeObserver(read)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const total = series.reduce((a, d) => a + d.count, 0)
  const max = Math.max(...series.map((d) => d.count), 0)
  const fmt = (iso: string) =>
    new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" })

  // Round the axis up to something readable rather than to the raw peak.
  const niceMax = max <= 4 ? 4 : Math.ceil(max / 5) * 5
  const plotW = Math.max(0, w - AXIS_W - PAD_R)
  const x = (i: number) =>
    AXIS_W + (series.length > 1 ? (i / (series.length - 1)) * plotW : plotW / 2)
  const y = (v: number) => PAD_T + (1 - v / niceMax) * (H - PAD_T - PAD_B)

  const line = series.map((d, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(d.count).toFixed(1)}`).join(" ")
  const area = series.length
    ? `${line} L${x(series.length - 1).toFixed(1)},${y(0).toFixed(1)} L${x(0).toFixed(1)},${y(0).toFixed(1)} Z`
    : ""
  const gradId = `ac-${title.replace(/\W+/g, "")}`
  const peak = max > 0 ? series.findIndex((d) => d.count === max) : -1
  const active = hover != null ? series[hover] : null

  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex items-baseline justify-between mb-3 gap-3">
        <h3 className="text-sm font-bold text-on-surface">{title}</h3>
        {/* The headline number. A hero figure beats making the reader sum the plot. */}
        <span className="text-xs text-on-surface-variant shrink-0">
          <span className="text-on-surface font-bold">{total}</span> in {series.length}d
        </span>
      </div>

      <div ref={wrapRef} className="relative">
        {total === 0 ? (
          <div
            className="flex items-center justify-center text-xs text-on-surface-variant/60 border border-dashed border-[#3a4a40]/30 rounded-lg"
            style={{ height: H }}
          >
            {emptyLabel}
          </div>
        ) : (
          <>
            {/* w===0 on the very first paint, before the observer has measured. Render
                nothing rather than a chart collapsed at x=0. */}
            {w > 0 && (
              <svg
                width={w}
                height={H}
                role="img"
                aria-label={`${title}: ${total} total over ${series.length} days, peak ${max}`}
                onMouseLeave={() => setHover(null)}
                onMouseMove={(e) => {
                  const r = e.currentTarget.getBoundingClientRect()
                  const rel = e.clientX - r.left - AXIS_W
                  if (plotW <= 0) return
                  const i = Math.round((rel / plotW) * (series.length - 1))
                  setHover(Math.min(series.length - 1, Math.max(0, i)))
                }}
              >
                <defs>
                  <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={hue} stopOpacity="0.28" />
                    <stop offset="100%" stopColor={hue} stopOpacity="0.02" />
                  </linearGradient>
                </defs>

                {/* Recessive gridlines + y labels. Three lines only: a dense grid
                    competes with the data it is supposed to support. */}
                {[0, 0.5, 1].map((f) => {
                  const v = niceMax * (1 - f)
                  const yy = PAD_T + f * (H - PAD_T - PAD_B)
                  return (
                    <g key={f}>
                      <line
                        x1={AXIS_W} x2={w - PAD_R} y1={yy} y2={yy}
                        stroke="rgba(255,255,255,0.06)" strokeWidth="1"
                      />
                      <text
                        x={AXIS_W - 6} y={yy + 3} textAnchor="end"
                        className="fill-[#7d8a83]" style={{ fontSize: 9 }}
                      >
                        {Math.round(v)}
                      </text>
                    </g>
                  )
                })}

                <path d={area} fill={`url(#${gradId})`} />
                <path
                  d={line} fill="none" stroke={hue} strokeWidth="2"
                  strokeLinejoin="round" strokeLinecap="round"
                />

                {/* Peak marker, directly labelled. Selective labelling — one number on
                    the point that matters, never a number on all 30. */}
                {peak >= 0 && (
                  <>
                    <circle cx={x(peak)} cy={y(max)} r="4" fill={hue} stroke="#18221d" strokeWidth="2" />
                    <text
                      x={Math.min(Math.max(x(peak), AXIS_W + 10), w - PAD_R - 10)}
                      y={Math.max(y(max) - 9, 9)}
                      textAnchor="middle" className="fill-on-surface"
                      style={{ fontSize: 10, fontWeight: 700 }}
                    >
                      {max}
                    </text>
                  </>
                )}

                {/* Crosshair. Required by default on line/area per the house viz rules. */}
                {hover != null && (
                  <>
                    <line
                      x1={x(hover)} x2={x(hover)} y1={PAD_T} y2={H - PAD_B}
                      stroke="rgba(255,255,255,0.22)" strokeWidth="1"
                    />
                    <circle cx={x(hover)} cy={y(series[hover].count)} r="4.5" fill={hue} stroke="#18221d" strokeWidth="2" />
                  </>
                )}
              </svg>
            )}

            {active && (
              <div
                className="pointer-events-none absolute -top-1 whitespace-nowrap bg-[#0a100d] border border-[#3a4a40]/40 rounded-md px-2 py-1 text-[11px] text-on-surface z-10"
                // Clamped so the tooltip never hangs off either edge of the card.
                style={{ left: Math.min(Math.max(x(hover!) - 40, 0), Math.max(0, w - 96)) }}
              >
                {fmt(active.date)} · <span className="font-bold">{active.count}</span>
                {unit ? ` ${unit}` : ""}
              </div>
            )}

            <div className="flex justify-between mt-1 text-[10px] text-on-surface-variant/70" style={{ paddingLeft: AXIS_W }}>
              <span>{fmt(series[0]?.date ?? "")}</span>
              <span>{fmt(series[series.length - 1]?.date ?? "")}</span>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

export default AreaChart
