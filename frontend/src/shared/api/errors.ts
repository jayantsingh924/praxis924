/*
 * Praxis924 — normalize an API error into a user-facing message.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */

export function extractError(err: any, fallback = "Something went wrong"): string {
  const appMsg = err?.response?.data?.error?.message
  if (typeof appMsg === "string" && appMsg) return appMsg
  // FastAPI 422s put an ARRAY of {loc,msg,type} in detail — rendering that
  // object as a React child crashes the page, so normalize to a string.
  const detail = err?.response?.data?.detail
  if (Array.isArray(detail)) {
    const msgs = detail.map((d: any) => d?.msg ?? String(d)).filter(Boolean)
    if (msgs.length) return msgs.join("; ")
  } else if (typeof detail === "string" && detail) {
    return detail
  }
  return err?.message || fallback
}
