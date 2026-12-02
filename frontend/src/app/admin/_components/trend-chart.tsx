/*
 * Praxis924 — admin: real Recharts trend chart (admin-analytics-recharts, P1.1).
 * Replaces the hand-rolled SVG `area-chart.tsx` — real axes, dates, an
 * exact-value hover tooltip, responsive sizing, a real empty state.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 *
 * Carries forward `area-chart.tsx`'s MEASURED house rule rather than
 * re-deciding chart styling from scratch: running this product's palette
 * validator against the card surface (#18221d) found mint↔teal at ΔE 8.2
 * (hard fail, floor 15) and mint↔sand at ΔE 5.7 under protanopia — no two of
 * this product's brand hues can safely carry two series by colour alone. So
 * every chart here is SINGLE-SERIES, ONE HUE, named in its own title — never
 * a multi-series/legend chart.
 */
"use client"

import {
  Area, AreaChart as RAreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts"
import type { DayCount } from "../../../services/admin-analytics-service"

const H = 180

function fmtDate(iso: string): string {
  return new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" })
}

/** Custom tooltip matching this dashboard's dark card styling — Recharts'
 * default tooltip is a white box, which would be the one visibly foreign
 * element on an otherwise dark-themed page. */
function TrendTooltip({
  active, payload, unit,
}: { active?: boolean; payload?: { payload: DayCount }[]; unit?: string }) {
  if (!active || !payload?.length) return null
  const point = payload[0].payload
  return (
    <div className="bg-[#0a100d] border border-[#3a4a40]/40 rounded-md px-2.5 py-1.5 text-[11px] text-on-surface">
      {fmtDate(point.date)} · <span className="font-bold">{point.count}</span>
      {unit ? ` ${unit}` : ""}
    </div>
  )
}

export function TrendChart({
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
  const total = series.reduce((a, d) => a + d.count, 0)

  return (
    <div className="bg-[#18221d] border border-[#3a4a40]/20 rounded-xl p-5">
      <div className="flex items-baseline justify-between mb-3 gap-3">
        <h3 className="text-sm font-bold text-on-surface">{title}</h3>
        {/* The headline number. A hero figure beats making the reader sum the plot. */}
        <span className="text-xs text-on-surface-variant shrink-0">
          <span className="text-on-surface font-bold">{total}</span> in {series.length}d
        </span>
      </div>

      {total === 0 ? (
        <div
          className="flex items-center justify-center text-xs text-on-surface-variant/60 border border-dashed border-[#3a4a40]/30 rounded-lg"
          style={{ height: H }}
        >
          {emptyLabel}
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={H}>
          <RAreaChart data={series} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id={`tc-${title.replace(/\W+/g, "")}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={hue} stopOpacity={0.28} />
                <stop offset="100%" stopColor={hue} stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" vertical={false} />
            <XAxis
              dataKey="date"
              tickFormatter={fmtDate}
              stroke="#7d8a83"
              tick={{ fontSize: 10, fill: "#7d8a83" }}
              tickLine={false}
              axisLine={{ stroke: "rgba(255,255,255,0.08)" }}
              minTickGap={24}
            />
            <YAxis
              stroke="#7d8a83"
              tick={{ fontSize: 9, fill: "#7d8a83" }}
              tickLine={false}
              axisLine={false}
              width={28}
              allowDecimals={false}
            />
            <Tooltip content={<TrendTooltip unit={unit} />} cursor={{ stroke: "rgba(255,255,255,0.22)" }} />
            <Area
              type="monotone"
              dataKey="count"
              stroke={hue}
              strokeWidth={2}
              fill={`url(#tc-${title.replace(/\W+/g, "")})`}
              activeDot={{ r: 4.5, fill: hue, stroke: "#18221d", strokeWidth: 2 }}
            />
          </RAreaChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}

export default TrendChart
