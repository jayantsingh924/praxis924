/*
 * Praxis924 — registers the PWA service worker (public/sw.js) on mount.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect } from "react"

export function PwaRegister() {
  useEffect(() => {
    if (!("serviceWorker" in navigator)) return

    // NEVER register in development, and actively unregister a worker left over
    // from a production (Docker) session on the same origin.
    //
    // Why this is load-bearing: sw.js caches /_next/static/ CACHE-FIRST. In a
    // production build those filenames are content-hashed, so a new build is a
    // new URL and the cache can't go stale. `next dev` serves STABLE names
    // (/_next/static/chunks/main-app.js), so the same URL keeps hitting the
    // worker's cached production bytes — and the dev server's edits never reach
    // the browser. Symptom: "npm run dev shows the old UI", with no amount of
    // rebuilding or reloading fixing it (2026-07-31).
    if (process.env.NODE_ENV !== "production") {
      navigator.serviceWorker.getRegistrations()
        .then((regs) => regs.forEach((r) => r.unregister()))
        .catch(() => {})
      caches?.keys?.()
        .then((keys) => keys.forEach((k) => caches.delete(k)))
        .catch(() => {})
      return
    }

    navigator.serviceWorker.register("/sw.js").catch(() => {})
  }, [])

  return null
}
