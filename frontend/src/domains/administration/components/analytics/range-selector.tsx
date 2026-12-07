/*
 * Praxis924 — admin: 7d / 30d / 90d range selector (admin-analytics-recharts, P1.1).
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

export type TrendRangeDays = 7 | 30 | 90

const OPTIONS: { days: TrendRangeDays; label: string }[] = [
  { days: 7, label: "7d" },
  { days: 30, label: "30d" },
  { days: 90, label: "90d" },
]

export function RangeSelector({
  value, onChange,
}: { value: TrendRangeDays; onChange: (days: TrendRangeDays) => void }) {
  return (
    <div className="inline-flex rounded-lg border border-[#3a4a40]/30 p-0.5 bg-[#0f1714]">
      {OPTIONS.map((opt) => (
        <button
          key={opt.days}
          type="button"
          onClick={() => onChange(opt.days)}
          aria-pressed={value === opt.days}
          className={`px-3 py-1 rounded-md text-xs font-medium transition-colors ${
            value === opt.days
              ? "bg-primary/15 text-primary"
              : "text-on-surface-variant hover:text-on-surface"
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  )
}

export default RangeSelector
