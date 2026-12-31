// Praxis924 service worker — static-asset caching + offline fallback only.
// Deliberately does NOT touch /api/v1/* or /uploads/* (learner progress, lesson
// content, and the Lucy chat SSE stream must always hit the network — caching
// them risks serving stale or cross-account data).
const CACHE_VERSION = "praxis924-v1"
const OFFLINE_URL = "/offline.html"

const PRECACHE_URLS = [OFFLINE_URL]

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE_VERSION).then((cache) => cache.addAll(PRECACHE_URLS)))
})

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_VERSION).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  )
})

// New versions wait in the "waiting" state until the page explicitly asks them
// to take over (see PwaUpdateBanner), rather than silently hijacking already-open
// tabs the moment install finishes.
self.addEventListener("message", (event) => {
  if (event.data?.type === "SKIP_WAITING") self.skipWaiting()
})

// ── Offline exercise-attempt queue replay ──────────────────────────────────
// Mirrors the object store shape written by src/domains/learning/api/offline-queue.ts.
// Duplicated in plain JS here (not imported) since this file isn't bundled.
const OFFLINE_DB_NAME = "praxis924-offline"
const OFFLINE_STORE_NAME = "exercise-attempts"

function openOfflineDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(OFFLINE_DB_NAME, 1)
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains(OFFLINE_STORE_NAME)) {
        req.result.createObjectStore(OFFLINE_STORE_NAME, { keyPath: "id" })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

async function replayQueuedAttempts() {
  const db = await openOfflineDb()
  const attempts = await new Promise((resolve, reject) => {
    const tx = db.transaction(OFFLINE_STORE_NAME, "readonly")
    const req = tx.objectStore(OFFLINE_STORE_NAME).getAll()
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })

  for (const attempt of attempts) {
    try {
      const res = await fetch(`/api/v1/progress/exercises/${attempt.exerciseId}/attempt`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(attempt.token ? { Authorization: `Bearer ${attempt.token}` } : {}),
        },
        body: JSON.stringify({
          answer: attempt.answer ?? null,
          option_index: attempt.optionIndex ?? null,
          content_version: attempt.contentVersion ?? null,
          lesson_id: attempt.lessonId ?? null,
          recall: attempt.recall ?? false,
        }),
      })
      // 409: the question was replaced, so this answer can never be marked. Drop it.
      if (res.ok || res.status === 409) {
        const tx = db.transaction(OFFLINE_STORE_NAME, "readwrite")
        tx.objectStore(OFFLINE_STORE_NAME).delete(attempt.id)
      }
      // A non-ok response (e.g. an expired snapshotted token) is left queued —
      // the foreground flush (real apiClient, with token refresh) is the
      // reliable fallback for that case.
    } catch {
      // Still offline — rethrow so the browser retries this sync with backoff.
      throw new Error("offline-queue-replay-failed")
    }
  }
}

self.addEventListener("sync", (event) => {
  if (event.tag === "exercise-attempt-sync") {
    event.waitUntil(replayQueuedAttempts())
  }
})

// ── Web Push ────────────────────────────────────────────────────────────
self.addEventListener("push", (event) => {
  if (!event.data) return
  let payload
  try {
    payload = event.data.json()
  } catch {
    return
  }
  event.waitUntil(
    self.registration.showNotification(payload.title || "Praxis924", {
      body: payload.body || "",
      icon: "/icon-192.png",
      badge: "/icon-192.png",
      data: { url: payload.url || "/dashboard" },
    })
  )
})

self.addEventListener("notificationclick", (event) => {
  event.notification.close()
  const targetUrl = event.notification.data?.url || "/dashboard"
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if (new URL(client.url).pathname === targetUrl && "focus" in client) {
          return client.focus()
        }
      }
      return self.clients.openWindow(targetUrl)
    })
  )
})

self.addEventListener("fetch", (event) => {
  const { request } = event
  if (request.method !== "GET") return

  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith("/api/v1/") || url.pathname.startsWith("/uploads/")) return

  // Page navigations: network-first so learners always see fresh content;
  // fall back to a cached offline page only when the network is unreachable.
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() => caches.match(OFFLINE_URL))
    )
    return
  }

  // Hashed, immutable build assets: cache-first.
  if (url.pathname.startsWith("/_next/static/")) {
    event.respondWith(
      caches.match(request).then(
        (cached) =>
          cached ||
          fetch(request).then((response) => {
            const clone = response.clone()
            caches.open(CACHE_VERSION).then((cache) => cache.put(request, clone))
            return response
          })
      )
    )
    return
  }
})
