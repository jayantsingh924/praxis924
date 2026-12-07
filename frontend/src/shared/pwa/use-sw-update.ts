/*
 * Praxis924 — detects a waiting (already-installed, not-yet-active) service
 * worker so the UI can prompt the user to refresh instead of the worker
 * silently taking over an open tab.
 * Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
 */
"use client"

import { useEffect, useState } from "react"

export function useSwUpdate() {
  const [waitingWorker, setWaitingWorker] = useState<ServiceWorker | null>(null)

  useEffect(() => {
    if (!("serviceWorker" in navigator)) return
    let reloaded = false

    const onControllerChange = () => {
      if (reloaded) return
      reloaded = true
      window.location.reload()
    }
    navigator.serviceWorker.addEventListener("controllerchange", onControllerChange)

    navigator.serviceWorker.ready.then((registration) => {
      // A worker already sitting in "waiting" when this page loaded (e.g. a
      // deploy happened while the tab was closed) — only relevant if there's
      // an existing controller (i.e. this isn't the very first install).
      if (registration.waiting && navigator.serviceWorker.controller) {
        setWaitingWorker(registration.waiting)
      }

      registration.addEventListener("updatefound", () => {
        const installing = registration.installing
        if (!installing) return
        installing.addEventListener("statechange", () => {
          if (installing.state === "installed" && navigator.serviceWorker.controller) {
            setWaitingWorker(installing)
          }
        })
      })
    })

    return () => navigator.serviceWorker.removeEventListener("controllerchange", onControllerChange)
  }, [])

  const applyUpdate = () => {
    waitingWorker?.postMessage({ type: "SKIP_WAITING" })
  }

  return { updateAvailable: waitingWorker !== null, applyUpdate }
}
