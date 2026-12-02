/*
 * Praxis924 — UTC-safe datetime parsing.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

/**
 * The backend serializes naive UTC datetimes (e.g. "2026-07-08T05:52:32.066")
 * with no "Z" or offset suffix. Per the ECMAScript date-parsing spec, a
 * date-time string with no timezone designator is parsed as LOCAL time, not
 * UTC — so `new Date(...)` on a raw backend timestamp silently shifts every
 * displayed time by the browser's UTC offset. Force UTC interpretation when
 * the string doesn't already carry a zone marker.
 */
export function parseUtc(dateStr: string): Date {
  const hasTimezone = /Z$|[+-]\d{2}:?\d{2}$/.test(dateStr)
  return new Date(hasTimezone ? dateStr : `${dateStr}Z`)
}

/**
 * Seconds → a short human duration. `"45"` → `45s`, `"125"` → `2m 5s`,
 * `"3661"` → `1h 1m`.
 *
 * Lives here because the same function had been copy-pasted into three files
 * (the admin user page, the PDF report builder, and the runs page). Two of the
 * copies now import this one; `admin/runs/[runId]/page.tsx` keeps its own,
 * because that file belongs to another workstream and is not mine to edit.
 */
export function formatDuration(totalSeconds: number): string {
  if (totalSeconds < 60) return `${totalSeconds}s`
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60
  if (hours > 0) return `${hours}h ${minutes}m`
  return `${minutes}m ${seconds}s`
}

/** Milliseconds → the same short form. Attempts record `duration_ms`. */
export function formatDurationMs(ms: number): string {
  return formatDuration(Math.round(ms / 1000))
}
