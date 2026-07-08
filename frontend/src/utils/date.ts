/*
 * Praxis924 — UTC-safe datetime parsing.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. All Rights Reserved.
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
