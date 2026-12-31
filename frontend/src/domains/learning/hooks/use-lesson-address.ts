/*
 * Praxis924 — the open lesson screen, read from the address bar.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useCallback, useEffect, useMemo, useState } from "react"
import { useSearchParams } from "next/navigation"
import type { LearnPart, LessonScreen } from "../lib/lesson-steps"

/** Which screen is open lives in the address, so refresh, Back and a shared link keep it.
 *
 *  `window.location` is the truth, not useSearchParams: right after a refresh and Back, a quick
 *  click was seen to change the address while useSearchParams stayed on the old screen. */
export function useLessonAddress() {
  const params = useSearchParams()
  const [search, setSearch] = useState(() => params.toString())

  useEffect(() => {
    const read = () => setSearch(window.location.search)
    read()
    window.addEventListener("popstate", read)
    return () => window.removeEventListener("popstate", read)
  }, [params])

  // Native pushState on purpose: it does not ask the server to render the same lesson again.
  const go = useCallback((to: LessonScreen, part?: LearnPart, replace = false) => {
    const url = new URL(window.location.href)
    for (const key of ["step", "part", "checkpoint", "block"]) url.searchParams.delete(key)
    if (to !== "start") url.searchParams.set("step", to)
    if (part) url.searchParams.set("part", part)
    window.history[replace ? "replaceState" : "pushState"](null, "", url)
    setSearch(url.search)
  }, [])

  return { address: useMemo(() => new URLSearchParams(search), [search]), go }
}
